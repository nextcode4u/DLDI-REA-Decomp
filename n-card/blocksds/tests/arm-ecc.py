"""Replay the compiled DLDI in the existing ARMv4T fixture with NAND bit errors."""
import ctypes as c
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "r20/unified"))
from test_format_roundtrip import BUFFER, Driver, formatted_nand

if not __debug__:
    raise SystemExit("Run with assertions enabled")
elf, library = map(Path, sys.argv[1:])
lib = c.CDLL(str(library.resolve()))
lib.udisk_payload_ecc.argtypes = [c.c_char_p, c.c_void_p]
lib.udisk_payload_ecc.restype = None
for pages, ident in [(64, 0x0500F1EC), (128, 0x2500F1EC)]:
    nand, report, base = formatted_nand(lib, pages, 0x40000)
    d = Driver(elf, nand, lib, ident, base, pages, armv4t=True)
    assert d.call("nrio_startup")
    data = d.read(0, 1)
    row = d.row()
    original = nand[row]
    assert original[:512] == data
    for pos in (0, 127, 255, 256, 511):
        damaged = bytearray(original)
        damaged[pos] ^= 0x80
        nand[row] = bytes(damaged)
        assert d.read(0, 1, alignment=1) == data
        assert nand[row] == damaged and not d.mutations
    damaged[511] ^= 1
    nand[row] = bytes(damaged)
    assert not d.call("nrio_read_sectors", 0, 1, BUFFER)
    assert not d.call("nrio_write_sectors", 0, 1, BUFFER)
    assert not d.mutations
    nand[row] = original
    assert d.call("nrio_startup") and d.read(0, 1) == data
    print(f"{pages} pages/block passed correction, two-bit rejection and remount")
