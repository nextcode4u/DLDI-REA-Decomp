"""Write local-only reference inputs for further offline analysis."""
import argparse
from pathlib import Path
from struct import unpack_from

from original import reference_data

FIRMWARE = {"check": 0xcc3b8, "writer": 0xcf508}


def ihex(data):
    def record(address, kind, chunk):
        row = bytes((len(chunk), address >> 8, address & 255, kind)) + chunk
        return ":" + (row + bytes((-sum(row) & 255,))).hex().upper()

    return "\n".join([record(i, 0, data[i:i + 16]) for i in range(0, len(data), 16)]
                     + [record(0, 1, b"")]) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("exe", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    exe = args.exe.read_bytes()
    seed = reference_data(exe)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "table.bin").write_bytes(seed)
    for name, at in FIRMWARE.items():
        size, = unpack_from("<I", exe, at)
        data = exe[at + 4:at + 4 + size]
        (args.output / (name + ".ihx")).write_text(ihex(data), encoding="ascii")
