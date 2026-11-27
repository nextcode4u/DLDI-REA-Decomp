#!/usr/bin/env python3
"""Replay the ARM9 loader and ARM7 handoff from a user-supplied logical dump.

Requires Python Unicorn 2.x and a host C compiler. No ROM files are bundled.
"""
import ctypes as c
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP

BASE, STOP = 0x02000000, 0x02001000
SHARED, HANDOFF = 0x027ffe00, 0x027ffe60
AUX_CMD, ROMCTRL, DATA = 0x040001a8, 0x040001a4, 0x04100010
DEST9, DEST7 = 0x02100000, 0x03801000
START9, START7 = 0x4000, 0x8800
ARM9_LEN, ARM7_LEN = 0x508, 0x40
HEADER = bytearray(512)
struct.pack_into("<IIII", HEADER, 0x20, START9, DEST9, DEST9, ARM9_LEN)
struct.pack_into("<IIII", HEADER, 0x30, START7, DEST7, DEST7, ARM7_LEN)


def fixture(offset, count):
    return bytes(HEADER[:count]) if not offset else bytes((i + (offset >> 9)) & 255 for i in range(count))


def original(paths):
    rom = Path(paths[0]).read_bytes()
    off9, _, ram9, size9 = struct.unpack_from("<4I", rom, 0x20)
    off7, _, ram7, size7 = struct.unpack_from("<4I", rom, 0x30)
    assert ram9 == BASE and size9 >= 0x800 and ram7 == 0x03800000 and size7 == 0x40
    u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    for start, size in [(BASE, 0x200000), (0x027ff000, 0x1000), (ram7, 0x2000),
                        (0x04000000, 0x10000), (DATA & ~0xfff, 0x1000)]:
        u.mem_map(start, size)
    u.mem_write(BASE, rom[off9:off9 + 0x800])
    u.mem_write(ram7, rom[off7:off7 + size7])
    card_type = rom[8:12]
    u.mem_write(SHARED + 8, card_type)
    u.reg_write(UC_ARM_REG_SP, 0x021fe000)
    u.reg_write(UC_ARM_REG_LR, STOP)
    log = []
    pending = bytearray()

    def write(e, _, address, size, value, __):
        if address != ROMCTRL or size != 4 or not value & 0x80000000:
            return
        cmd = bytes(e.mem_read(AUX_CMD, 8))
        log.append((cmd if cmd[0] != 0x66 else cmd[:1] + bytes(7), value))
        if cmd[0] == 0xb7:
            pending[:] = fixture(int.from_bytes(cmd[1:5], "big"), 512)
        else:
            pending[:] = bytes(4)

    def read(e, _, address, size, __, ___):
        if address == ROMCTRL and size == 4:
            e.mem_write(address, struct.pack("<I", 0x80800000 if pending else 0))
        elif address == DATA and size == 4:
            assert len(pending) >= 4
            e.mem_write(address, bytes(pending[:4]))
            del pending[:4]

    u.hook_add(UC_HOOK_MEM_READ, read)
    u.hook_add(UC_HOOK_MEM_WRITE, write)
    u.emu_start(BASE + 0x5ec, STOP, count=200_000)
    signal = int.from_bytes(u.mem_read(HANDOFF, 4), "little")
    assert signal in (0x1918027e, 0x1118027e) and len(log) == 9
    expected_header = bytearray(HEADER[:0x170])
    struct.pack_into("<I", expected_header, HANDOFF - SHARED, signal)
    assert u.mem_read(SHARED, 0x170) == expected_header
    arm9 = bytes(u.mem_read(DEST9, ARM9_LEN))
    arm7 = bytes(u.mem_read(DEST7, ARM7_LEN))
    u.emu_start(ram7, DEST7, count=100)
    assert u.reg_read(UC_ARM_REG_PC) == DEST7
    return log, int.from_bytes(card_type, "little"), signal, arm9, arm7


XFER = c.CFUNCTYPE(c.c_bool, c.c_void_p, c.POINTER(c.c_uint8), c.c_uint32,
                   c.POINTER(c.c_uint8), c.c_size_t)
LOAD = c.CFUNCTYPE(c.c_bool, c.c_void_p, c.c_uint32, c.POINTER(c.c_uint8), c.c_size_t)
HAND = c.CFUNCTYPE(None, c.c_void_p, c.c_uint32, c.c_uint32)


class Bus(c.Structure):
    _fields_ = [("context", c.c_void_p), ("transfer", XFER), ("load", LOAD), ("handoff", HAND)]


def replay(path, lib):
    original_log, card_type, expected, arm9, arm7 = original([path])
    log, received = [], {}

    @XFER
    def transfer(_, raw, control, dest, count):
        cmd = bytes(raw[:8])
        log.append((cmd, control))
        data = fixture(int.from_bytes(cmd[1:5], "big"), count) if cmd[0] == 0xb7 else bytes(count)
        c.memmove(dest, data, count)
        return True

    @LOAD
    def load(_, addr, data, count):
        received.update((addr + i, v) for i, v in enumerate(data[:count]))
        return True

    signal = []

    @HAND
    def handoff(_, address, value):
        signal.append((address, value))

    assert lib.ncard_arm9_load_next(c.byref(Bus(None, transfer, load, handoff)), card_type, expected)
    assert log == original_log, (log, original_log)
    assert signal == [(HANDOFF, expected)]
    assert bytes(received[DEST9 + i] for i in range(ARM9_LEN)) == arm9
    assert bytes(received[DEST7 + i] for i in range(ARM7_LEN)) == arm7
    print(f"{Path(path).name}: {len(log)} transfers and both loaded binaries match")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: trace_original.py logical-cart-rom.nds [more.nds ...]")
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp) / "boot.so"
        subprocess.run(["cc", "-shared", "-fPIC", "-I", str(root / "include"),
                        str(root / "source/arm9.c"), "-o", str(lib)], check=True)
        instance = c.CDLL(str(lib))
        instance.ncard_arm9_load_next.argtypes = [c.POINTER(Bus), c.c_uint32, c.c_uint32]
        instance.ncard_arm9_load_next.restype = c.c_bool
        for path in sys.argv[1:]:
            replay(path, instance)
