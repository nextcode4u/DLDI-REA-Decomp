"""Check the linked BlocksDS demo's DLDI dispatch after patching.

Pass the SDK demo's ELF, its unpatched ROM, the driver, and a patched ROM.
This uses the real ARM9 libnds code with emulated EXMEMCNT. It does not run
ARM7 IPC or mount the cart. Use the demo on hardware for those checks.
"""
from pathlib import Path
import os
import struct
import subprocess
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP


def check(elf, original, driver_path, patched):
    symbols = {}
    listing = subprocess.check_output([os.getenv("READELF", "readelf"), "-sW", elf],
                                      text=True)
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) == 8 and fields[0][:-1].isdigit() and fields[6] != "UND":
            symbols[fields[-1]] = int(fields[1], 16)

    base, driver, rom = (path.read_bytes() for path in (original, driver_path, patched))
    offset, _, load, length = struct.unpack_from("<4I", base, 0x20)
    at = base.index(b" Chishm\0") - 4
    slot = 1 << base[at + 15]
    assert slot == 16384 and len(rom) == len(base)
    assert rom[:at] == base[:at] and rom[at + slot:] == base[at + slot:]
    assert rom[at + 13:at + 16] == bytes((14, 8, 14))

    stub = symbols["_io_dldi_stub"]
    delta = stub - struct.unpack_from("<I", driver, 0x40)[0]
    for i in (*range(0x40, 0x60, 4), *range(0x68, 0x80, 4)):
        value = struct.unpack_from("<I", driver, i)[0]
        assert (value + delta) & 0xFFFFFFFF == struct.unpack_from("<I", rom, at + i)[0]
    assert rom[at + 0x80:at + len(driver)] == driver[0x80:]
    bss, bss_end = struct.unpack_from("<2I", rom, at + 0x58)
    assert not any(rom[at + bss - stub:at + bss_end - stub])

    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x02000000, 0x400000)
    cpu.mem_map(0x04000000, 0x1000)
    cpu.mem_write(load, rom[offset:offset + length])
    cpu.reg_write(UC_ARM_REG_SP, 0x023FF000)

    def call(name, arg=0):
        stop = 0x023FE000
        cpu.reg_write(UC_ARM_REG_LR, stop)
        cpu.reg_write(UC_ARM_REG_R0, arg & 0xFFFFFFFF)
        cpu.emu_start(symbols[name], stop, count=10000)
        assert cpu.reg_read(UC_ARM_REG_PC) == stop, name
        return cpu.reg_read(UC_ARM_REG_R0)

    for label, select, arm7 in (("Auto", -1, True), ("ARM9", 0, False), ("ARM7", 1, True)):
        call("dldiSetMode", select)
        interface = call("dldiGetInternal")
        assert call("dldiGetMode") == arm7
        assert interface == (symbols["__io_dldi_arm7_interface"] if arm7 else stub + 0x60)
        assert int.from_bytes(cpu.mem_read(interface + 4, 4), "little") == 0x123
        exmemcnt = int.from_bytes(cpu.mem_read(0x04000204, 2), "little")
        assert bool(exmemcnt & 0x800) == arm7
        print(f"{patched.name} {label}: DLDI interface and Slot-1 owner match")


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
