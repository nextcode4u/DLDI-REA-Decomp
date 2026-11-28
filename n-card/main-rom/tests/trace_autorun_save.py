#!/usr/bin/env python3
"""Replay stock uDisk autorun and XMenu save code with mocked I/O. No device access."""
import argparse
import hashlib
from pathlib import Path
import struct

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (
    UC_ARM_REG_FP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
    UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP,
)

from trace_xmenu import BASE, STOP, RAM, STACK, init

UDISK = (
    "a8621518504c91f8e3d51e5db743c15de253f869506103e00a3daca82fcc1bd0",
    "9c83cfa1bbfb9b928ccabc4403144480ba1428a80d069908f76fd3d56a49c686",
)
XMENU = "e6570e7fe26bebb924993853980c5061cdab4b6cc9eb66027324631e53c270a1"
PATHS = ("/autorun1.nds", "/autorun2.nds", "/autorun3.nds", "/xmenu.dat")
PAIRS = ((0x0b600000, 0x0c000000), (0x0b6b0000, 0x0c200000),
         (0x0b740000, 0x0c330000), (0x0b6b0000, 0x0c200000))


def arm9(path, digests):
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() in digests, f"Different ROM revision: {path}"
    offset, _, load, size = struct.unpack_from("<4I", data, 0x20)
    assert load == BASE and offset + size <= len(data)
    return data[offset:offset + size]


def reg(u, *regs):
    return tuple(u.reg_read(r) for r in regs)


def word(u, address, value=None):
    if value is None:
        return struct.unpack("<I", u.mem_read(address, 4))[0]
    u.mem_write(address, struct.pack("<I", value))


def string(u, address):
    return bytes(u.mem_read(address, 64)).split(b"\0", 1)[0].decode("ascii")


def returned(u, result=None):
    if result is not None:
        u.reg_write(UC_ARM_REG_R0, result)
    u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))


def autorun(arm, available):
    u = init(arm)
    u.mem_map(0x04000000, 0x1000)
    fat, output = RAM, RAM + 0x8000
    word(u, fat + 0x24, 32)
    word(u, fat + 0x1c, 64)
    searched, commands = [], []

    def hook(e, address, size, _):
        r0, r1, r2 = reg(e, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)
        if address in (0x02000388, 0x0201f154, 0x0201ee94, 0x02015290, 0x02000324):
            returned(e)
        elif address == 0x0202a6a4:
            returned(e, 1)
        elif address == 0x0202a6b0:
            returned(e, fat)
        elif address == 0x0202a6bc:
            path = string(e, r2)
            searched.append(path)
            word(e, r1 + 4, 2)
            returned(e, 0 if path in available else 0xffffffff)
        elif address == 0x0202a6c8:
            returned(e, 0)
        elif address == 0x0202a6d4:
            returned(e, 0x700000 + r0)
        elif address == 0x0202a6e0:
            returned(e, 0x0fffffff)
        elif address == 0x02015bf8:
            returned(e, output)
        elif address == 0x0201edf4:
            e.mem_write(r0, bytes(r2))
            returned(e, r0)
        elif address == 0x02000810:
            assert (r1, r2, word(e, r0)) == (4, 0x200000, 0x708000)
            returned(e, 1)
        elif address == 0x0202a638:
            assert r0 == 0xc1 and r2 == 0
            commands.append(r1)
            returned(e)
        elif address == 0x02000414:
            e.reg_write(UC_ARM_REG_PC, STOP)

    u.hook_add(UC_HOOK_CODE, hook)
    u.emu_start(0x020008e4, STOP, count=10000)
    assert u.reg_read(UC_ARM_REG_PC) == STOP
    return searched, commands


def xmenu_setup(arm, selector, patch_ok):
    u = init(arm)
    word(u, STACK + 12, selector)
    word(u, STACK + 8, RAM)
    u.reg_write(UC_ARM_REG_R0, 0)
    u.reg_write(UC_ARM_REG_R1, 0x021e3048)
    calls = []

    def hook(e, address, size, _):
        if address == 0x02007730:
            calls.append(reg(e, UC_ARM_REG_R0, UC_ARM_REG_R1))
            returned(e, 0 if patch_ok else 0xffffffff)

    u.hook_add(UC_HOOK_CODE, hook)
    u.emu_start(0x02009214, 0x0200925c, count=100)
    assert u.reg_read(UC_ARM_REG_PC) == 0x0200925c
    assert calls == ([(RAM, 4)] if selector == 4 else [])
    assert u.reg_read(UC_ARM_REG_FP) == int(selector == 4 and patch_ok)
    if selector == 4:
        assert word(u, 0x020657cc) == 0x80000


def xmenu_overlay(arm):
    # Exercise the stock relocation and temporary file writes with a
    # synthetic header/ARM7 window. Stub the game-specific patch finders.
    u = init(arm)
    u.mem_map(0x027ff000, 0x1000)
    u.mem_map(0x0b000000, 0x1000)  # Mock the Slot-2 byte read on this branch.
    path, header, region = RAM, RAM + 0x8000, RAM + 0x20000
    u.mem_write(path, b"/test.nds\0")
    u.reg_write(UC_ARM_REG_R0, path)
    u.reg_write(UC_ARM_REG_R1, 4)
    u.reg_write(UC_ARM_REG_R2, 1)
    rom_header = bytearray(0x4000)
    struct.pack_into("<I", rom_header, 0x20, 0x4000)
    struct.pack_into("<4I", rom_header, 0x30, 0x9000, 0x02380000, 0x02380000, 0x200)
    rom_window = bytearray(0x3c000)
    struct.pack_into("<I", rom_window, 0x1000, 0x0380fffc)
    files, writes = [], []

    def hook(e, address, size, _):
        r0, r1, r2, r3 = reg(e, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
        if address == 0x0201f1e8:
            returned(e, {len(rom_header): header, len(rom_window): region}[r0])
        elif address == 0x02027968:
            assert string(e, r0) == "/test.nds" and string(e, r1) == "rb"
            returned(e, 1)
        elif address == 0x02027c84:
            assert r3 == 1
            data = {header: rom_header, region: rom_window}[r0]
            assert r1 * r2 == len(data)
            e.mem_write(r0, bytes(data))
            returned(e, len(data))
        elif address == 0x02029870:
            e.mem_write(r0, bytes(e.mem_read(r1, r2)))
            returned(e, r0)
        elif address in (0x020284ec, 0x02002528, 0x020272bc, 0x0201e880):
            returned(e, 0)
        elif address == 0x02005a54:
            returned(e, 0x027fca00)
        elif address in (0x02000824, 0x020002e4, 0x02000584, 0x02001de4):
            returned(e, 0)
        elif address == 0x020020fc:
            e.mem_write(r3, bytes(52))
            returned(e, 0)
        elif address == 0x02034aa8:
            files.append(string(e, r2))
            returned(e, 2)
        elif address == 0x02034afc:
            assert r1 == 2
            writes.append(bytes(e.mem_read(r2, r3)))
            returned(e, r3)
        elif address == 0x02034ab4:
            returned(e, 0)

    u.hook_add(UC_HOOK_CODE, hook)
    u.emu_start(0x02007730, STOP, count=30000)
    assert u.reg_read(UC_ARM_REG_PC) == STOP and u.reg_read(UC_ARM_REG_R0) == 0, (reg(u, UC_ARM_REG_PC, UC_ARM_REG_R0), files, [len(b) for b in writes])
    assert files == ["/DSYSTEM/SYSTEM.SDB"]
    assert word(u, 0x021e3038) == 0x8000
    assert word(u, 0x021e303c) == 0x40000
    assert [len(b) for b in writes] == [0x4000, 0x3c000]
    assert struct.unpack_from("<I", writes[1], 0x1000)[0] == 0x027fca48
    assert struct.unpack_from("<I", rom_window, 0x1000)[0] == 0x0380fffc
    print("Stock patch relocated an ARM7 literal and wrote header/ARM7 chunks to SYSTEM.SDB.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("udisk", type=Path, help="archived N-Card/Dumps/udisk.nds or nand_stable_25/udisk.nds")
    p.add_argument("xmenu", type=Path, help="stock xmenu.dat from the nrioTool starter bundle")
    args = p.parse_args()
    udisk, xmenu = arm9(args.udisk, UDISK), arm9(args.xmenu, (XMENU,))
    for mask in range(16):
        available = {path for i, path in enumerate(PATHS) if mask & 1 << i}
        searched, commands = autorun(udisk, available)
        slot = next((i for i, path in enumerate(PATHS) if path in available), None)
        assert searched == list(PATHS if slot is None else PATHS[:slot+1])
        assert commands == ([] if slot is None else list(PAIRS[slot]))
    for i, pair in enumerate(PAIRS):
        print(f"{PATHS[i]}: " + " ".join(f"{n:08X}" for n in pair))
    for selector in (1, 2, 3, 4):
        for patch_ok in (False, True):
            xmenu_setup(xmenu, selector, patch_ok)
    print("XMenu selector 4 requests the ARM7 patch and reserves 0x80000 save bytes.")
    xmenu_overlay(xmenu)


if __name__ == "__main__":
    main()
