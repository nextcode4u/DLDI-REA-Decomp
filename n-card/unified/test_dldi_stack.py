"""Exercise relocated DLDI callbacks within an ARM7 thread's stack budget."""

import ctypes as c
from pathlib import Path
import struct
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_SP

from test_format_roundtrip import BUFFER, PAGE, STACK, Driver, formatted_nand

# Leave 128 bytes for the caller out of Calico's 1024-byte thread stack.
CALLER_RESERVE = 128
DRIVER_BUDGET = 1024 - CALLER_RESERVE


def check(elf, lib, pages, nand_id):
    nand, report, base = formatted_nand(lib, pages, 0x40000)

    def new_driver(image):
        dldi = Driver(elf, image, lib, nand_id, base, pages)
        dldi.cpu.reg_write(UC_ARM_REG_SP, STACK - CALLER_RESERVE)
        lowest = STACK - CALLER_RESERVE

        def on_write(uc, _access, addr, _size, _val, _):
            nonlocal lowest
            sp = uc.reg_read(UC_ARM_REG_SP)
            lowest = min(lowest, sp)
            assert sp >= STACK - 1024, f"ARM7 stack overflow: {STACK-CALLER_RESERVE-sp} bytes"
            assert addr >= STACK - 1024, f"Write below ARM7 stack: {addr:#x}"

        dldi.cpu.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=STACK - 4096, end=STACK - 1)
        return dldi, lambda: STACK - CALLER_RESERVE - lowest

    driver, stack_used = new_driver(nand)
    assert driver.call("nrio_startup")
    assert driver.word("nrio_sector_capacity") == report.sectors
    assert driver.read(0, 1, alignment=1)[3:11] == b"DSGBAFLS"
    # Exercise an unaligned request through a zone switch and writeback.
    lba = (62 * pages * 4) - 2
    data = driver.read(lba, 4, alignment=3)
    driver.write(lba, data, alignment=1)
    assert driver.read(lba, 4, alignment=3) == data
    assert not driver.call("nrio_write_sectors", report.sectors, 1, BUFFER)
    assert driver.call("nrio_shutdown")
    assert stack_used() <= DRIVER_BUDGET
    print(f"{pages} pages/block: startup and unaligned I/O used up to {stack_used()} stack bytes")

    # Force two zones to alias a physical block in the last validation
    # window of the largest geometry, so a single-window check cannot pass.
    broken = dict(nand)
    last_window_block = 4096 if pages == 128 else 12288
    entry = (base + last_window_block * pages * PAGE) >> 16
    # Corrupt every candidate copy so startup cannot fall back to a valid one.
    copies = 0
    for page, data in nand.items():
        if not ((base - 0x100000) // PAGE <= page < base // PAGE and
                page % pages == 0 and data[PAGE+11] == 0xAB):
            continue
        record = bytearray(data)
        struct.pack_into(">H", record, 0, entry)
        struct.pack_into(">H", record, 128, entry)
        ecc = driver.ecc(bytes(record[:512]))
        for offset in (4, 8, 12):
            record[PAGE+offset:PAGE+offset+3] = ecc
        broken[page] = bytes(record)
        copies += 1
    assert copies
    driver, _ = new_driver(broken)
    assert not driver.call("nrio_startup"), "Duplicate block across zones was accepted"
    assert not driver.word("nrio_sector_capacity")
    print(f"{pages} pages/block: cross-zone alias in final validation window rejected")


if __name__ == "__main__":
    library = c.CDLL(str(Path(sys.argv[2]).resolve()))
    library.udisk_payload_ecc.argtypes = [c.c_char_p, c.c_void_p]
    library.udisk_payload_ecc.restype = None
    for geometry, nand_id in ((64, 0x0555D5EC), (128, 0x2555D5EC)):
        check(Path(sys.argv[1]), library, geometry, nand_id)
