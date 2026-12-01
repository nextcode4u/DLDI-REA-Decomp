"""Check that no scanner-based relocation is needed by the BlocksDS build."""

import os
from pathlib import Path
import re
import struct
import subprocess
import sys


def check(elf, features=None, private=False):
    image = elf.with_suffix(".dldi").read_bytes()
    base, data_end, *_, bss, bss_end = struct.unpack_from("<8I", image, 0x40)
    if features is not None:
        assert struct.unpack_from("<I", image, 0x64)[0] == features
    assert image[13:15] == bytes((14, 0x08)), "Expected 16 KiB and FIX_BSS only"
    assert data_end == bss == base + len(image)
    assert bss <= bss_end <= base + 0x4000 - 512, "FAT cache sector must fit"

    # Keep only the relocation types that remain valid when the image moves.
    relative = {"R_ARM_REL32", "R_ARM_THM_CALL", "R_ARM_JUMP24", "R_ARM_V4BX",
                "R_ARM_CALL", "R_ARM_THM_JUMP24", "R_ARM_PREL31"}
    output = subprocess.check_output([os.getenv("READELF", "readelf"), "-rW", elf],
                                     text=True)
    header_words = []
    # The private extensions store function offsets, not absolute pointers.
    private_offsets = {}
    if private:
        assert image[0x80:0x88] == b"NRMP\x01\x00\x00\x00"
        private_offsets[0x88] = "nrio_committed_nand_address"
        if image[0x8c:0x90] == b"NRSP":
            assert image[0x8c:0x94] == b"NRSP\x01\x00\x00\x00"
            private_offsets[0x94] = "nrio_retail_save_geometry"
    section = ""
    for line in output.splitlines():
        match = re.match(r"Relocation section '\.rel(\.[^']+)'", line)
        if match:
            section = match[1]
        elif section in {".header", ".crt0", ".text", ".rodata", ".data", ".got"}:
            fields = line.split()
            if len(fields) < 3 or not fields[2].startswith("R_ARM_"):
                continue
            if section in {".header", ".crt0"} and int(fields[0], 16) < base + 0x80:
                offset = int(fields[0], 16) - base
                if offset in (0x0d, 0x0e):
                    expected = "__dldi_header_driver_size" if offset == 0x0d else "__dldi_header_fix_flags"
                    assert fields[2] == "R_ARM_ABS8" and fields[4] == expected, line
                else:
                    assert fields[2] == "R_ARM_ABS32", line
                    header_words.append(offset)
            elif section == ".crt0" and (offset := int(fields[0], 16) - base) in private_offsets:
                assert fields[2] == "R_ARM_ABS32" and fields[4] == private_offsets.pop(offset), line
                stored, = struct.unpack_from("<I", image, offset)
                assert stored == int(fields[3], 16) - base
            else:
                assert fields[2] in relative, line
    assert not private_offsets
    assert sorted(header_words) == [*range(0x40, 0x60, 4), *range(0x68, 0x80, 4)]

    # Linker-generated veneers may contain literals without ELF relocations.
    for pos in range(0x80, len(image), 4):
        pointer, = struct.unpack_from("<I", image, pos)
        assert not base <= pointer < base + 0x4000, f"Absolute-looking word at {pos:#x}"
    print(f"Position-independent driver verified, {bss_end-base} of 16384 bytes used")


if __name__ == "__main__":
    check(Path(sys.argv[1]), int(sys.argv[2], 0) if len(sys.argv) > 2 else None,
          private="--private" in sys.argv[3:])
