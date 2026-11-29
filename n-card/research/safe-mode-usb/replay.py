"""Replay the stock DLL and ExpressCard safe-mode NAND routines offline."""
import argparse
import hashlib
import struct
from pathlib import Path

from unicorn import (
    Uc, UC_ARCH_ARM, UC_ARCH_X86, UC_MODE_ARM, UC_MODE_32, UC_HOOK_CODE,
    UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE,
)
from unicorn.arm_const import (
    UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_LR,
    UC_ARM_REG_PC, UC_ARM_REG_SP,
)
from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP

DLL_SHA = "f471744ea8d3f02658319a2dd4106e1580b849d692bc57ecd3e6a035a4da49e0"
ROM_SHA = "3ed349c27cdacecb95d1d66491b899a183cadcdb3547242d8ed27d1e83c6d2ee"
FIRE_SHA = "59d20d42698979b98cf8fc4555299f88640009b940e8298c303c74f69e66612a"
BASE = 0x02000000
STOP = 0x02fff000
U32 = struct.Struct("<I")


def read32(uc, address):
    return U32.unpack(uc.mem_read(address, 4))[0]


def load_pe(data):
    pe = U32.unpack_from(data, 0x3c)[0]
    count = struct.unpack_from("<H", data, pe + 6)[0]
    opt = struct.unpack_from("<H", data, pe + 20)[0]
    base = U32.unpack_from(data, pe + 52)[0]
    size = U32.unpack_from(data, pe + 80)[0]
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(base, size)
    for i in range(count):
        _, va, n, off = struct.unpack_from("<4I", data, pe + 24 + opt + i * 40 + 8)
        if n:
            uc.mem_write(base + va, data[off:off+n])
    return uc


def host(dll, pc, args, block=None):
    uc = load_pe(dll)
    uc.mem_map(0x01000000, 0x20000)
    uc.mem_map(0x03000000, 0x1000)
    stack, handle, buf, stop = 0x0101f000, 0x01000000, 0x01002000, 0x03000000
    uc.mem_write(buf, block if block is not None else bytes(0x2400))
    uc.mem_write(stack, struct.pack("<" + "I" * (2 + len(args)),
                                   stop, handle, *(buf if x is None else x for x in args)))
    uc.reg_write(UC_X86_REG_ESP, stack)
    frames = []

    def skip(uc, addr, size, opaque):
        sp = uc.reg_read(UC_X86_REG_ESP)
        if addr == 0x40192c:
            p = read32(uc, sp + 8)
            cdb_len = uc.mem_read(p, 1)[0]
            length = read32(uc, p + 0x14)
            direction = uc.mem_read(p + 0x11, 1)[0]
            cdb = bytes(uc.mem_read(p + 1, cdb_len))
            # Only inspect the documented part of initialized logo/spare packets.
            off = int.from_bytes(cdb[4:8], "big")
            use = min(length, 0x840 if off else 0x800)
            payload = (bytes(uc.mem_read(read32(uc, p + 0x18), use))
                       if not direction and length else b"")
            frames.append((cdb, direction, length, payload))
        uc.reg_write(UC_X86_REG_EAX, 1)
        uc.reg_write(UC_X86_REG_EIP, read32(uc, sp))
        uc.reg_write(UC_X86_REG_ESP, sp + (4 if addr == 0x40192c else 8))

    for entry in (0x40192c, 0x45f2a8):  # USB transfer and sleep
        uc.hook_add(UC_HOOK_CODE, skip, begin=entry, end=entry)
    uc.emu_start(pc, stop, count=200000)
    assert uc.reg_read(UC_X86_REG_EIP) == stop
    return frames


def target(arm9, cdb, length, page, spare, *, dispatcher_shift=0):
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(BASE, 0x00400000)
    uc.mem_map(STOP, 0x1000)
    uc.mem_map(0x04000000, 0x1000)
    uc.mem_map(0x04100000, 0x1000)
    uc.mem_map(0x0b000000, 0x1000)
    uc.mem_write(BASE, arm9)
    # First feed an actual CBW into the original dispatcher.
    cbw = struct.pack("<IIIBBB", 0x43425355, 1, length, 0, 0, len(cdb)) + cdb
    assert len(cbw) == 31
    uc.mem_write(0x0b000000, cbw)
    uc.mem_write(0x020140b1, b"\x1f")
    uc.mem_write(0x02014000, U32.pack(0x10000))
    uc.reg_write(UC_ARM_REG_SP, 0x023ff000)
    uc.reg_write(UC_ARM_REG_LR, STOP)
    uc.emu_start(0x020021ac + dispatcher_shift, STOP, count=4000)
    assert uc.reg_read(UC_ARM_REG_PC) == STOP
    callback = 0x02005150 + dispatcher_shift
    assert read32(uc, 0x02024128) == callback
    assert read32(uc, 0x02014008) == length
    assert uc.mem_read(0x020140b2, 1) == b"\x01"

    # Run that callback with staged USB data. Stub status/USB boundary calls.
    code = []
    commands = []
    fifo = []
    busy = 0

    def control(uc, address, size, opaque):
        if address == 0x02000e3c:
            code.append(uc.reg_read(UC_ARM_REG_R0))
        if address == 0x02000dbc:
            uc.reg_write(UC_ARM_REG_R0, 0x80808080)
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    def mmio_write(uc, access, address, size, value, opaque):
        nonlocal busy
        if address == 0x040001a4:
            frame = bytes(uc.mem_read(0x040001a8, 8))
            commands.append(frame)
            busy = 128 if frame[0] == 0xd3 else 0
        else:
            fifo.append(value)

    def mmio_read(uc, access, address, size, value, opaque):
        result = 0x80800000 if busy else 0x00800000
        uc.mem_write(address, U32.pack(result))

    def fifo_count(uc, access, address, size, value, opaque):
        nonlocal busy
        busy = max(busy - 1, 0)

    for entry in (0x02000dbc, 0x02000e3c, 0x02000f3c, 0x02001948):
        uc.hook_add(UC_HOOK_CODE, control, begin=entry, end=entry)
    uc.hook_add(UC_HOOK_MEM_WRITE, mmio_write, begin=0x040001a4, end=0x040001a4)
    uc.hook_add(UC_HOOK_MEM_WRITE, mmio_write, begin=0x04100010, end=0x04100010)
    uc.hook_add(UC_HOOK_MEM_WRITE, fifo_count, begin=0x04100010, end=0x04100010)
    uc.hook_add(UC_HOOK_MEM_READ, mmio_read, begin=0x040001a4, end=0x040001a4)
    uc.mem_write(0x02014128, page + spare)
    uc.mem_write(0x02013ffc, U32.pack(0x02014128))
    # Use a larger total than this chunk so the callback won't enter USB completion.
    for reg, value in ((UC_ARM_REG_R0, 0x0201408f), (UC_ARM_REG_R1, length),
                       (UC_ARM_REG_R2, length * 2), (UC_ARM_REG_LR, STOP)):
        uc.reg_write(reg, value)
    uc.emu_start(callback, STOP, count=100000)
    assert uc.reg_read(UC_ARM_REG_PC) == STOP
    return code, commands, fifo


def check(dll, arm9):
    pairs = []
    for mode in (1, 2, 3, 99):
        writes = host(dll, 0x4038e4, (None, mode))
        assert [int.from_bytes(w[0][4:8], "big") for w in writes] == [
            0, 0x800, 0x1000, 0x1800, 0x2000, 0x2800,
        ]
        assert all(w[0][:4] == b"\x95\x00\x0a\x00" and w[2] == 0xa00 for w in writes)
        main = writes[0][3]
        assert main[:4] == b"gao\x00" and main[0x13] == 0xcf
        pairs.append(main[0xe:0x10].hex())
    assert pairs == ["6000", "6b20", "7433", "7433"]
    print("Windows _nand_writelogob selectors 1/2/3/default:", ", ".join(pairs))
    addr = 0x80000
    page = bytes((x * 131 + x // 512) & 255 for x in range(2048))
    spare = bytes((x * 17 + 5) & 255 for x in range(64))
    [(cdb, direction, length, payload)] = host(dll, 0x403528, (addr, None, len(page)), page)
    assert not direction and length == 0x800 and payload == page
    assert cdb == bytes.fromhex("95000800000800000000080000000000")
    code, frames, fifo = target(arm9, cdb, length, page, spare)
    assert code == [0xd1618000, 0xd1611000]
    assert len(frames) == 5 and frames[0][:2] == bytes.fromhex("d154")
    assert len(fifo) == 512
    for i, frame in enumerate(frames[1:]):
        data = b"".join(U32.pack(w) for w in fifo[i*128:(i+1)*128])
        assert frame[:7] == bytes.fromhex("d300ffffffffff")
        assert frame[7:] + data[:511] == page[i*512:(i+1)*512]
    print("0x800 USB write reaches four D3 main-data streams with no explicit spare")
    [(cdb, direction, length, payload)] = host(dll, 0x403580, (addr, None), page + spare)
    assert not direction and length == 0xa00 and payload == page + spare
    assert cdb == bytes.fromhex("95000a000008000000000a0000000000")
    code, frames, fifo = target(arm9, cdb, length, page, spare)
    assert code == [0xd1618000, 0xd1611000]
    assert not fifo and len(frames) == 1 + (2048 + 64) // 4
    assert frames[0][:2] == bytes.fromhex("d154")
    assert all(f[:2] == bytes.fromhex("d144") for f in frames[1:])
    assert b"".join(f[2:6] for f in frames[1:]) == page + spare
    print("0xA00 USB logo path forwards 2,048 main plus 64 host spare bytes verbatim")
    assert target(arm9, cdb[:4] + bytes(4) + cdb[8:], length, page, spare) == ([], [], [])
    print("This safe-mode ROM rejects address zero before issuing NAND program commands")

    for address, accepted in (
        (0, False), (0x3f800, False), (0x40000, True),
        (0xfc0000, True), (0xfc0800, False),
        (0x0ffff800, False), (0x10000000, False), (0x10000800, False),
    ):
        [(cdb, direction, length, payload)] = host(
            dll, 0x403528, (address, None, len(page)), page
        )
        assert int.from_bytes(cdb[4:8], "big") == address
        assert not direction and length == len(page) and payload == page
        code, frames, fifo = target(arm9, cdb, length, page, spare)
        if accepted:
            assert len(code) == 2 and len(frames) == 5 and len(fifo) == 512
        else:
            assert not (code or frames or fifo)
    print("DLL keeps full USB addresses across 256 MiB. Stock ARM9 rejects them.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dll", type=Path)
    p.add_argument("safe_rom", type=Path)
    args = p.parse_args()
    dll, rom = args.dll.read_bytes(), args.safe_rom.read_bytes()
    if hashlib.sha256(dll).hexdigest() != DLL_SHA:
        p.error("need stock UsbDll.dll from the N-Card 1.45 v25 package")
    if hashlib.sha256(rom).hexdigest() not in (ROM_SHA, FIRE_SHA):
        p.error("need the pinned ExpressCard or 8 Gbit DS Fire Link safe-mode dump")
    load, _, _, size = struct.unpack_from("<4I", rom, 0x20)
    check(dll, rom[load:load + size])
