#!/usr/bin/env python3
"""Read-only checks for a logical ROM, raw block-0 main and packed spare."""
from pathlib import Path
from struct import unpack_from
import sys
from zlib import crc32


def inspect(rom, main, spare):
    if len(rom) < 0x1000 or len(main) < 0x800 or len(spare) < 0x180:
        raise ValueError("ROM header window, first raw page, or boot spare records missing")
    arm7_offset, _, _, arm7_bytes = unpack_from("<4I", rom, 0x30)
    p0 = spare[:0x40]
    masked = b"\xff" * 32 + p0[32:]

    def compare(left, right):
        return f"{sum(a == b for a, b in zip(left, right))}/{len(right)}"

    print("ROM CRC32", f"{crc32(rom):08X}")
    print("ROM 0000–03FF vs main 0400–07FF", compare(rom[:0x400], main[0x400:0x800]))
    print("ROM 0400–043F vs spare page 0", compare(rom[0x400:0x440], p0))
    for lo, hi, expected in [(0x400, 0x800, p0), (0x800, 0xc00, masked)]:
        copies = sum(rom[off:off + 0x40] == expected for off in range(lo, hi, 0x80))
        print(f"ROM {lo:04X}–{hi-1:04X}: {copies}/8 records match expected pattern")
    print("ROM 0C00–0FFF vs main 0000–03FF", compare(rom[0xc00:0x1000], main[:0x400]))
    nonzero = [i for i, b in enumerate(main[:0x400]) if b]
    print("Raw prefix begins gao:", main[:3] == b"gao",
          "last nonzero offset:", f"0x{nonzero[-1]:X}" if nonzero else "none")
    print("ASIC setup word (header +8):", f"{unpack_from('<I', rom, 8)[0]:08X}")
    if arm7_bytes == 0x40 and arm7_offset <= len(rom) - arm7_bytes:
        arm7 = rom[arm7_offset:arm7_offset + arm7_bytes]
        for page in (1, 4, 5):
            print(f"ROM ARM7 vs spare page {page}", compare(arm7, spare[page*64:(page+1)*64]))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: inspect_capture.py cart-rom.nds main.bin spare.bin")
    inspect(*(Path(p).read_bytes() for p in sys.argv[1:]))
