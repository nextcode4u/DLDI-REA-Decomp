"""Compare the real nrioTool NAND object with the stock safe-mode spare stream."""
import argparse
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import (
    UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP,
)

from replay import BASE, STOP, ROM_SHA, FIRE_SHA, target
from hashlib import sha256

CTRL, FIFO = 0x040001a4, 0x04100010


def native(code, entry, page, record, fail=False):
    machine = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    machine.mem_map(BASE, 0x400000)
    machine.mem_map(0x04000000, 0x1000)
    machine.mem_map(0x04100000, 0x1000)
    machine.mem_map(STOP, 0x1000)
    machine.mem_write(BASE, code)
    data = 0x02200000
    machine.mem_write(data, record + b"\xff" * 4)
    for reg, val in ((UC_ARM_REG_SP, 0x023ff000), (UC_ARM_REG_R0, page),
                     (UC_ARM_REG_R1, data), (UC_ARM_REG_LR, STOP | 1)):
        machine.reg_write(reg, val)

    frame = b""
    pending = 0
    frames, words = [], []

    def write(uc, access, address, size, value, context):
        nonlocal pending, frame
        if address == CTRL:
            frame = bytes(uc.mem_read(CTRL + 4, 8))
            frames.append((frame, value))
            pending = 128 if frame[0] == 0xd3 else 0
        else:
            words.append(value)
            pending -= 1

    def read(uc, access, address, size, value, context):
        if address == CTRL:
            v = 0x80800000 if pending else 0x00800000
        else:
            v = (0xc1 if fail else 0xc0) if frame[0] == 0xd0 else 0x80808080
        uc.mem_write(address, struct.pack("<I", v))

    for address in (CTRL, FIFO):
        machine.hook_add(UC_HOOK_MEM_WRITE, write, begin=address, end=address)
        machine.hook_add(UC_HOOK_MEM_READ, read, begin=address, end=address)
    machine.emu_start(entry | 1, STOP, count=150000)
    assert machine.reg_read(UC_ARM_REG_PC) == STOP
    return machine.reg_read(UC_ARM_REG_R0), frames, words


def check(code, entry, arm9):
    for seed in (0, 0xffff, 0xa956):
        data = bytes((seed + i * 17 + i // 512) & 255 for i in range(2048))
        spare = bytes(((seed >> i % 9) + i * 61) & 255 for i in range(64))
        stock_cdb = bytes.fromhex("95000a000008000000000a0000000000")
        _, stock_frames, _ = target(arm9, stock_cdb, 0xa00, data, spare)
        expected = [f[2:6] for f in stock_frames[1+512:]]
        assert b"".join(expected) == spare

        for page in (0, 1, 256, 0x10000):
            ret, trace, words = native(code, entry, page, data + spare)
            assert ret == 1 and len(words) == 512
            frames = [f for f, _ in trace]
            assert frames[0][:3] == b"\xd1\x61\x80"
            assert frames[1] == bytes((0xd1, 0x55, 0, 0, page & 255,
                                      (page >> 8) & 255, (page >> 16) & 255, 0))
            assert frames[22][:3] == b"\xd1\x61\x10"
            assert len([f for f in frames if f[:2] == b"\xd1\x44"]) == 16
            assert [f[2:6] for f in frames[6:22]] == expected
            assert all(f[:2] == b"\xd1\x44" and f[6] == 0 for f in frames[6:22])
            for i, f in enumerate(frames[2:6]):
                part = b"".join(struct.pack("<I", w) for w in words[i*128:(i+1)*128])
                assert f[0] == 0xd3 and f[7:] + part[:511] == data[i*512:(i+1)*512]
        assert native(code, entry, 0, data + spare, fail=True)[0] == 0
    print("nrioTool matched all 16 stock spare words at four page addresses with three inputs")
    print("nrioTool preserved main data and rejected a simulated program-status failure")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("safe_rom", type=Path)
    parser.add_argument("nrio_arm_text", type=Path)
    parser.add_argument("program_symbol", type=lambda v: int(v, 0))
    args = parser.parse_args()
    rom = args.safe_rom.read_bytes()
    if sha256(rom).hexdigest() not in (ROM_SHA, FIRE_SHA):
        parser.error("need the pinned ExpressCard or 8 Gbit Fire Link image")
    at, _, _, size = struct.unpack_from("<4I", rom, 0x20)
    check(args.nrio_arm_text.read_bytes(), args.program_symbol, rom[at:at+size])
