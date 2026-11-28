"""Replay the supplied increased-limit stage2 ROM without accessing a device."""
import argparse
import hashlib
import struct
from pathlib import Path

from replay import (
    BASE, DLL_SHA, STOP, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_ARM, Uc,
    UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP, host, target,
)

PATCH_SHA = "1b62c0fbe496a88947820350e8cb3e998f9d1ea18dd5983c9cfb540a1783cb12"
LIMIT = 0x06C00000


def erase(arm9, address):
    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    uc.mem_map(BASE, 0x400000)
    uc.mem_map(STOP, 0x1000)
    uc.mem_write(BASE, arm9)
    uc.reg_write(UC_ARM_REG_SP, 0x023FF000)
    uc.reg_write(UC_ARM_REG_LR, STOP)
    uc.reg_write(UC_ARM_REG_R0, address)
    commands = []

    def control(uc, pc, size, opaque):
        commands.append(uc.reg_read(UC_ARM_REG_R0))
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    uc.hook_add(UC_HOOK_CODE, control, begin=0x02000E3C, end=0x02000E3C)
    uc.emu_start(0x02000F68, STOP, count=1000)
    assert uc.reg_read(UC_ARM_REG_PC) == STOP
    return commands


def check(dll, arm9):
    page, spare = bytes(2048), bytes(64)
    for address in (0, 0x3F800, 0x40000, 0xFC0800, LIMIT, LIMIT + 0x800,
                    0x07FFF800, 0x08000000, 0x0FFFF800, 0x10000000):
        expected = 0x40000 <= address <= LIMIT
        for pc, args, data in (
            (0x403528, (address, None, len(page)), page),
            (0x403580, (address, None), page + spare),
        ):
            [(cdb, _, length, _)] = host(dll, pc, args, data)
            assert int.from_bytes(cdb[4:8], "big") == address
            code, frames, fifo = target(arm9, cdb, length, page, spare, dispatcher_shift=8)
            if expected:
                assert code == [0xD1618000, 0xD1611000] and frames[0][:2] == b"\xd1\x54"
                assert len(fifo) == (512 if pc == 0x403528 else 0)
            else:
                assert not (code or frames or fifo)
        erases = erase(arm9, address)
        if expected:
            assert erases and erases[0] == 0xD1616000
            assert erases[1] & 0xFFFF0000 == 0xD1520000
        else:
            assert not erases
        print(f"{address:08X}: {'commands emitted' if expected else 'no commands'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dll", type=Path)
    parser.add_argument("rom", type=Path)
    args = parser.parse_args()
    dll, rom = args.dll.read_bytes(), args.rom.read_bytes()
    if hashlib.sha256(dll).hexdigest() != DLL_SHA or hashlib.sha256(rom).hexdigest() != PATCH_SHA:
        parser.error("need the pinned v25 UsbDll.dll and Apache's Increased Limit ROM")
    offset, _, _, size = struct.unpack_from("<4I", rom, 0x20)
    check(dll, rom[offset:offset + size])
