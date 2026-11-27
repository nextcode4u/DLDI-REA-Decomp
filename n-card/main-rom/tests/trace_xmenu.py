#!/usr/bin/env python3
"""Compare isolated stock XMenu functions against the C model (Unicorn 2.x)."""
import ctypes as c
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (
    UC_ARM_REG_FP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
    UC_ARM_REG_R2, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10,
    UC_ARM_REG_SP,
)

BASE, STOP, RAM, STACK = 0x02000000, 0x02110000, 0x02100000, 0x02104000
GET_PHYSICAL, NEXT_CLUSTER, SEND_COMMAND = 0x02034ac0, 0x02034acc, 0x02034a24


def init(arm):
    u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    u.mem_map(BASE, 0x200000)
    u.mem_write(BASE, arm)
    u.reg_write(UC_ARM_REG_SP, STACK)
    u.reg_write(UC_ARM_REG_LR, STOP)
    return u


def loop(arm):
    u = init(arm)
    inputs = []
    u.mem_write(RAM + 0x1c, struct.pack("<III", 32, 0, 64))
    for reg, v in [(UC_ARM_REG_R7, 2), (UC_ARM_REG_R8, 2), (UC_ARM_REG_R9, RAM + 0x100),
                   (UC_ARM_REG_R10, RAM), (UC_ARM_REG_FP, 0)]:
        u.reg_write(reg, v)

    def stub(e, address, size, user):
        if address == GET_PHYSICAL:
            logical = e.reg_read(UC_ARM_REG_R0)
            inputs.append(logical >> 9)
            e.reg_write(UC_ARM_REG_R0, logical + 0x400000)
        elif address == NEXT_CLUSTER:
            e.reg_write(UC_ARM_REG_R0, 5 if e.reg_read(UC_ARM_REG_R1) == 2 else 0x0fffffff)
        else:
            return
        e.reg_write(UC_ARM_REG_PC, e.reg_read(UC_ARM_REG_LR))

    u.hook_add(UC_HOOK_CODE, stub)
    u.emu_start(0x02006194, 0x02006200, count=5000)
    assert u.reg_read(UC_ARM_REG_PC) == 0x02006200 and len(inputs) == 4
    return inputs, struct.unpack("<4I", u.mem_read(RAM + 0x100, 16))


def commands(arm, start, end, value, *, map_select):
    u = init(arm)
    log = []
    if map_select:
        u.reg_write(UC_ARM_REG_R0, value)
    else:
        u.mem_write(STACK + 12, struct.pack("<I", value))

    def stub(e, address, size, user):
        if address == SEND_COMMAND:
            assert e.reg_read(UC_ARM_REG_R0) == 0xc1 and not e.reg_read(UC_ARM_REG_R2)
            log.append(e.reg_read(UC_ARM_REG_R1))
            e.reg_write(UC_ARM_REG_PC, e.reg_read(UC_ARM_REG_LR))
        elif address == 0x0200995c:
            e.emu_stop()

    u.hook_add(UC_HOOK_CODE, stub)
    u.emu_start(start, end, count=2000)
    assert u.reg_read(UC_ARM_REG_PC) == end
    return log


CALLBACK = c.CFUNCTYPE(c.c_bool, c.c_void_p, c.c_uint32, c.POINTER(c.c_uint32))


class Chain(c.Structure):
    _fields_ = [("context", c.c_void_p), ("next", CALLBACK), ("physical", CALLBACK),
                ("data", c.c_uint32), ("spc", c.c_uint32), ("max_cluster", c.c_uint32)]


def check(lib, arm):
    stock_inputs, stock_map = loop(arm)
    inputs = []

    @CALLBACK
    def next_cluster(_, cluster, out):
        out[0] = 5 if cluster == 2 else 0x0fffffff
        return True

    @CALLBACK
    def physical(_, sector, out):
        inputs.append(sector)
        out[0] = sector * 512 + 0x400000
        return True

    model_map, used = (c.c_uint32 * 4)(), c.c_size_t()
    lib.ncard_plan_file_map.argtypes = [c.POINTER(Chain), c.c_uint32, c.c_uint32,
                                       c.POINTER(c.c_uint32), c.c_size_t, c.POINTER(c.c_size_t)]
    lib.ncard_plan_file_map.restype = c.c_bool
    assert lib.ncard_plan_file_map(c.byref(Chain(None, next_cluster, physical, 32, 64, 5)),
                                   2, 4 * 0x4000, model_map, 4, c.byref(used))
    assert used.value == 4 and stock_map == tuple(model_map) and stock_inputs == inputs

    for address in (0x200000, 0x380000, 0x12345000):
        words = (c.c_uint32 * 3)()
        lib.ncard_map_select_words(address, words)
        assert commands(arm, 0x02005aa0, STOP, address, map_select=True) == list(words)

    for selector in range(6):
        words = (c.c_uint32 * 2)()
        lib.ncard_xmenu_save_words(selector, words)
        assert commands(arm, 0x02009858, 0x0200995c, selector, map_select=False) == list(words)
    print("Stock XMenu: fragmented FAT mapping, three map addresses and six save selectors match")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: trace_xmenu.py path/to/stock/xmenu.dat")
    rom = Path(sys.argv[1]).read_bytes()
    offset, _, ram, size = struct.unpack_from("<4I", rom, 0x20)
    assert ram == BASE and offset == 0x200 and size == 0xcc800
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "xmenu.so"
        subprocess.run(["cc", "-shared", "-fPIC", "-I", str(root / "include"),
                        str(root / "source/arm9.c"), str(root / "source/xmenu.c"),
                        "-o", str(path)], check=True)
        check(c.CDLL(str(path)), rom[offset:offset + size])
