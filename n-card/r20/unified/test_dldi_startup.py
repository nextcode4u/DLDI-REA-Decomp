"""Check the standalone BlocksDS driver with dirty BSS and on remount."""
import argparse
import ctypes as c
from pathlib import Path
import struct

from test_format_roundtrip import BUFFER, Driver, PAGE, SECTOR, formatted_nand


def exercise(elf, lib, pages, fill):
    nand, report, base = formatted_nand(lib, pages, 0x40000)
    nand_id = 0x2500F1EC if pages == 128 else 0x0500F1EC
    driver = Driver(elf, nand, lib, nand_id, base, pages, armv4t=True)
    image = elf.with_suffix(".dldi").read_bytes()
    start, end = struct.unpack_from("<2I", image, 0x58)
    if fill:
        # Model a loader which relocates the header but does not clear BSS.
        driver.cpu.mem_write(start + driver.delta, bytes([fill]) * (end - start))

    assert driver.call("nrio_startup")
    assert not driver.mutations
    assert driver.word("nrio_sector_capacity") == report.sectors
    if fill:
        # Startup uses the first 512 scratch bytes for validation, not its tail.
        # This also catches reintroduction of an indiscriminate BSS clear.
        assert bytes(driver.cpu.mem_read(driver.addr("nrio_scratch") + SECTOR, 8)) == bytes([fill]) * 8
    assert driver.read(0, 1)[510:] == b"\x55\xaa"

    # Seed all three zone caches, including partially programmed replacements.
    data = bytes((i * 29) & 255 for i in range(4 * SECTOR))
    lbas = [0, 62 * pages * 3 - 2, report.sectors - 5]
    for lba in lbas:
        driver.write(lba, data, alignment=1)
        assert driver.read(lba, 4) == data

    mutations = list(driver.mutations)
    # Failed startup must invalidate the previous mount even without shutdown.
    driver.nand_id = 0xffffffff
    assert not driver.call("nrio_startup")
    assert not driver.call("nrio_read_sectors", 0, 1, BUFFER)
    assert not driver.call("nrio_write_sectors", 0, 1, BUFFER)
    driver.nand_id = nand_id
    assert driver.call("nrio_startup")
    for lba in reversed(lbas):
        assert driver.read(lba, 4, alignment=1) == data
    assert driver.mutations == mutations

    assert driver.call("nrio_shutdown")
    assert driver.call("nrio_startup")
    # Write again after remount and compare the programmed NAND records
    # (including the spare bytes), not just logical reads.
    updated = data[SECTOR:2 * SECTOR][::-1]
    for lba in lbas:
        driver.write(lba + 1, updated)
        assert driver.read(lba, 4) == data[:SECTOR] + updated + data[2 * SECTOR:]
    assert nand[0][:PAGE] == b"boot" + b"\xff" * (PAGE - 4)
    return nand, driver.mutations


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("format_library", type=Path)
    args = parser.parse_args()
    lib = c.CDLL(str(args.format_library.resolve()))
    lib.udisk_payload_ecc.argtypes = [c.c_char_p, c.c_void_p]
    lib.udisk_payload_ecc.restype = None
    for pages in (64, 128):
        assert exercise(args.elf, lib, pages, 0) == exercise(args.elf, lib, pages, 0xa5)
        print(f"{pages} pages/block: poisoned and cleared BSS produce identical NAND")
