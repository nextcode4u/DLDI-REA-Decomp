"""Prepare a local DSFlash2 file without opening USB or writing to a cart."""
import argparse
import ctypes
from pathlib import Path

from original import reference_data

if __name__ == "__main__":
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("exe", type=Path, help="original DSFlash2 0.3Z executable")
    command.add_argument("input", type=Path, help="logical DS ROM image")
    command.add_argument("output", type=Path, help="new offline output file")
    args = command.parse_args()
    lib = ctypes.CDLL(str(Path(__file__).resolve().parents[1] /
                          "build/libdsflash2.so"))
    lib.dsflash2_prepare.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
    seed = reference_data(args.exe.read_bytes())
    data = args.input.read_bytes()
    image = ctypes.create_string_buffer(data, len(data))
    status = lib.dsflash2_prepare(image, len(data), seed)
    if not status:
        command.error("image was rejected")
    with args.output.open("xb") as f:
        f.write(image.raw)
    print("Prepared" if status == 1 else "Already prepared, copied unchanged")
