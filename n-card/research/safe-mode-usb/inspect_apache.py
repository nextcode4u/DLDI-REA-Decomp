"""Inspect Apache Thunder's split debug image and save database offline."""
import argparse
import configparser
import hashlib
import io
from pathlib import Path
import struct
from zipfile import ZipFile
import zlib

DBG_SHA = "8b5653491d9909249a6ef650009f5bec2857a11ec910626f9813ca50828d8f3f"
MENU_SHA = "e37109284238b8b934e2e3a6cc9cd62923b745d974cf1eed7686321a7dfa55c4"


def read_split(folder):
    stream = b"".join((folder / f"dbg.{ext}").read_bytes() for ext in ("z01", "z02", "zip"))
    if stream[:8] != b"PK\x07\x08PK\x03\x04":
        raise ValueError("not the expected split debug archive")
    _, flags, method, _, _, crc, packed, size, name_len, extra_len = struct.unpack_from(
        "<5H3I2H", stream, 8)
    if (flags & 9 or method != 8 or size != 70123520 or stream[34:34+name_len] != b"dbg.bin"):
        raise ValueError("not the known dbg.bin entry")
    pos = 34 + name_len + extra_len
    comp = zlib.decompressobj(-15)
    data = comp.decompress(stream[pos:pos+packed], size + 1)
    if len(data) != size or not comp.eof or zlib.crc32(data) != crc:
        raise ValueError("incomplete or corrupt split archive")
    if hashlib.sha256(data).hexdigest() != DBG_SHA:
        raise ValueError("need Apache's pinned dbg.bin")
    return data


def unpack_menu(data):
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
    from unicorn.arm_const import (
        UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
        UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC,
    )

    machine = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    machine.mem_map(0x02000000, 0x400000)
    machine.mem_map(0x03000000, 0x1000)
    off, _, base, size = struct.unpack_from("<4I", data, 0x20)
    image = data[off:off+size]
    packed_size, = struct.unpack_from("<I", image, 0x103b4)
    assert base == 0x02000000 and packed_size == 0xefd6
    machine.mem_write(base, image)
    for register, value in ((UC_ARM_REG_R0, 0x020013dc), (UC_ARM_REG_R1, packed_size),
                     (UC_ARM_REG_R2, 0x02320000), (UC_ARM_REG_R3, 0x023f0000),
                     (UC_ARM_REG_SP, 0x023ff000), (UC_ARM_REG_LR, 0x03000000)):
        machine.reg_write(register, value)
    machine.emu_start(0x02001228, 0x03000000, count=30000000)
    assert machine.reg_read(UC_ARM_REG_PC) == 0x03000000
    size, = struct.unpack("<I", machine.mem_read(0x023f0000, 4))
    assert size == 0x198e0
    menu = machine.mem_read(0x02320000, size)
    assert hashlib.sha256(menu).hexdigest() == MENU_SHA
    return menu


def summarize(data, save):
    a, b, base, count = struct.unpack_from("<4I", data, 0x1eff0)
    assert count <= 64 and (a, b, base, count) == (0, 0, 0, 3)
    print("menu table at logical 0x1F000, 0x24 bytes per record")
    for i in range(count):
        p = 0x1f000 + i * 0x24
        rom, size, kind, fourth = struct.unpack_from("<4I", data, p)
        title = data[p+16:p+34].split(b"\x00")[0].decode("ascii")
        code = data[rom+0xc:rom+0x10].decode("ascii")
        assert 0 < rom < rom + size <= len(data)
        assert data[rom+0xc0:rom+0xd0] == data[0xc0:0xd0]
        entry = save.getint(code, "savetype", fallback=None)
        print(f"{code}  {rom:08x} +{size:08x}  selector={kind}  "
              f"word3={fourth:08x}  INI={entry}  {title}")


def shared_table(path):
    with ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith("/main.bin"):
                continue
            main = archive.read(name)
            table = struct.unpack_from("<32I", main, 0x8000)
            print(name)
            print(f"  map {table[0]:08x}..{table[7]:08x}, "
                  f"following groups {[f'{table[i]:08x}' for i in (8, 16, 24)]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apache_folder", type=Path)
    parser.add_argument("--dumps", type=Path)
    parser.add_argument("--check-menu-code", action="store_true")
    args = parser.parse_args()
    with ZipFile(args.apache_folder / "dsgb.zip") as archive:
        exe = archive.read("dsflash2.exe")
        print("dsgb dsflash2.exe SHA-256", hashlib.sha256(exe).hexdigest())
        data = read_split(args.apache_folder)
        ini = configparser.ConfigParser()
        ini.read_file(io.StringIO(archive.read("SaveType.ini").decode("ascii")))
        summarize(data, ini)
        if args.check_menu_code:
            menu = unpack_menu(data)
            print(f"original ARM9 decompression produced {len(menu):,} bytes")
        if args.dumps:
            shared_table(args.dumps)
