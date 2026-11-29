"""Exercise the optional first-failure trace through the linked DLDI."""

import ctypes as c
from pathlib import Path
import struct
import sys

from test_format_roundtrip import BASE, BUFFER, Driver, formatted_nand


def test(elf, lib):
    def mount():
        nand, report, base = formatted_nand(lib, 128, 0x40000)
        dldi = Driver(elf, nand, lib, 0x2500F1EC, base, 128)
        assert dldi.call("nrio_startup")
        assert dldi.addr("nrio_bench_trace") == BASE + 0x80
        return dldi, report.sectors

    def trace(dldi):
        magic, version, *report = struct.unpack("<9I", dldi.cpu.mem_read(BASE + 0x80, 36))
        assert (magic, version) == (0x544F4952, 1)
        return report

    d, capacity = mount()
    d.write(0, d.read(0, 1))
    assert not d.call("nrio_write_sectors", capacity, 1, BUFFER)
    assert not d.call("nrio_write_sectors", 0, 0, BUFFER)
    assert trace(d) == [3, 1, 3, capacity, 1, capacity, 0x100]

    d, capacity = mount()
    d.cpu.mem_write(d.addr("nrio_bus_fault"), struct.pack("<I", 1))
    assert not d.call("nrio_write_sectors", 5, 1, BUFFER)
    assert trace(d) == [1, 0, 4, 5, 1, capacity, 0x100]

    d, capacity = mount()
    # Fail every erase allocation by returning a NAND program/erase fail status.
    d.cpu.hook_del(d.hooks["nrio_read_status"])
    d.hook("nrio_read_status", lambda: d.ret(0xC1))
    assert not d.call("nrio_write_sectors", 0, 1, BUFFER)
    assert trace(d) == [1, 0, 5, 0, 1, capacity, 0xC1]
    print("Trace verified: successful writes, first range failure, bus and NAND status")


if __name__ == "__main__":
    library = c.CDLL(str(Path(sys.argv[2]).resolve()))
    library.udisk_payload_ecc.argtypes = [c.c_char_p, c.c_void_p]
    library.udisk_payload_ecc.restype = None
    test(Path(sys.argv[1]), library)
