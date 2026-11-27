"""Read a BootlegDumps-style ZIP without extracting or modifying anything."""
import argparse
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

PAIRS = {(0x60, 0x00), (0x74, 0x33), (0x6b, 0x20)}


def prefix(data):
    if len(data) < 0x14 or data[:4] != b"gao\x00":
        return None
    return data[0xe], data[0xf], data[0x13]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    args = p.parse_args()
    print("Backup                       main bytes   0x0E/0x0F   0x13   XMenu pair")
    with ZipFile(args.archive) as archive:
        for item in sorted(archive.infolist(), key=lambda x: x.filename):
            path = PurePosixPath(item.filename)
            if path.name != "main.bin":
                continue
            with archive.open(item) as f:
                fields = prefix(f.read(0x14))
            if fields is None:
                print(f"{str(path.parent):28} {item.file_size:10}   no recognized prefix")
                continue
            a, b, c = fields
            verdict = "matches" if (a, b) in PAIRS else "not in traced set"
            print(f"{str(path.parent):28} {item.file_size:10}   {a:02X} {b:02X}       "
                  f"{c:02X}     {verdict}")
