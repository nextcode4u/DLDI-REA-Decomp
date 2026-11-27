import argparse
import ctypes as c
from pathlib import Path
import random
import struct
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))

lib = c.CDLL(str(root / "build/libdsflash2.so"))
lib.dsflash2_prepare.argtypes = [c.c_void_p, c.c_size_t, c.c_void_p]
lib.dsflash2_rounded_size.argtypes = [c.c_size_t]
lib.dsflash2_rounded_size.restype = c.c_size_t
lib.dsflash2_save_label.argtypes = [c.c_uint]
lib.dsflash2_save_label.restype = c.c_char_p


class Request(c.Structure):
    _fields_ = [("bytes", c.c_uint8 * 12), ("defined_mask", c.c_uint16),
                ("offset", c.c_uint32), ("transfer_size", c.c_size_t),
                ("out", c.c_void_p), ("input", c.c_int)]


Exchange = c.CFUNCTYPE(c.c_int, c.c_void_p, c.POINTER(Request),
                       c.POINTER(c.c_uint8))
lib.dsflash2_replay_burn.argtypes = [c.c_void_p, c.c_size_t, Exchange, c.c_void_p]


def fixture(code, length=0x20000):
    rng = random.Random(103)
    data = bytearray(rng.randrange(256) for _ in range(length))
    data[12:16] = code
    struct.pack_into("<I", data, 0x20, 0x4000)
    struct.pack_into("<2I", data, 0x4000, 0xe7ffdeff, 0xe7ffdeff)
    return bytes(data)


def prep(data, seed=None):
    image = c.create_string_buffer(data, len(data))
    return lib.dsflash2_prepare(image, len(data), seed), image.raw


def burn(failure_at=None, bad_checksum=False):
    data = fixture(b"TEST", 0x40000)
    frames = []

    @Exchange
    def capture(ctx, req, reply):
        req = req.contents
        out = c.string_at(req.out, req.transfer_size) if req.out else None
        frames.append((bytes(req.bytes), req.defined_mask, req.transfer_size, out))
        if req.input:
            reply[0] = (sum(data[req.offset:req.offset+0x20000])
                        + int(bad_checksum)) & 255
            reply[1] = 0
        return int(len(frames) != failure_at)

    ok = lib.dsflash2_replay_burn(data, len(data), capture, None)
    return ok, frames


Cycle = c.CFUNCTYPE(c.c_int, c.c_void_p, c.POINTER(c.c_uint8),
                    c.POINTER(c.c_uint8))
lib.dsflash2_writer_erase.argtypes = [Cycle, c.c_void_p, c.c_uint32, c.c_int,
                                     c.c_uint]
lib.dsflash2_writer_program_word.argtypes = [Cycle, c.c_void_p, c.c_uint32,
                                            c.c_uint8, c.c_uint8, c.c_uint]


def writer_cycles(exe=None):
    if exe:
        from replay_writer import replay

    observed = []
    reads = 0

    @Cycle
    def bus(ctx, command, status):
        nonlocal reads
        observed.append(bytes(command[:8]))
        if status:
            reads += 1
            status[0] = 0x80 if reads % 2 == 0 else 0
        return 1

    setup, address = 0x01020304, bytes.fromhex("01020304")
    write = lambda a, b: b"\x87" + address + bytes((a, b, b))
    read = b"\x00" + address + b"\x04" * 3
    assert lib.dsflash2_writer_erase(bus, None, setup, 0, 2)
    assert observed == [write(0x60, 0x60), write(0xd0, 0xd0), read, read]
    if exe:
        assert observed == replay(exe, 0x198b, setup)
    observed.clear()
    assert lib.dsflash2_writer_erase(bus, None, setup, 1, 2)
    assert observed == [write(0x20, 0x20), write(0xd0, 0xd0), read, read,
                        write(0x50, 0x50), write(0xff, 0xff)]
    if exe:
        assert observed == replay(exe, 0x165a, setup)
    observed.clear()
    assert lib.dsflash2_writer_program_word(bus, None, setup, 0x12, 0x34, 2)
    assert observed == [write(0x40, 0x40), write(0x12, 0x34), read, read]
    if exe:
        assert observed == replay(exe, 0x1933, setup, (0x12, 0x34))
    observed.clear()
    assert not lib.dsflash2_writer_erase(bus, None, setup, 1, 1)
    assert observed == [write(0x20, 0x20), write(0xd0, 0xd0), read]


def unit():
    rom = fixture(b"TEST")
    assert prep(rom[:0x4800])[0] == 0
    assert prep(rom)[0] == 0
    assert prep(rom[:0x4000] + bytes(8) + rom[0x4008:])[0] == 0
    unchanged = rom[:0x4000] + b"not prep" + rom[0x4008:]
    assert prep(unchanged) == (2, unchanged)
    seed = random.Random(8831).randbytes(0x1048)
    state, out = prep(rom, seed)
    assert state == 1 and len(out) == len(rom)
    assert out[0x200:0x1000] == bytes(0xe00)
    assert out[0x4800:] == rom[0x4800:]
    assert out[0x4000:0x4800] != rom[0x4000:0x4800]
    assert prep(rom, seed) == (1, out)
    assert [lib.dsflash2_rounded_size(x) for x in (0, 1, 0x20000, 0x20001,
                                                   0xffffffff)] == [
        0, 0x20000, 0x20000, 0x40000, 0]
    assert [lib.dsflash2_save_label(i) for i in range(5)] == [
        b"Unknow", b"EEPROM 4K", b"EEPROM 64K", b"FLASH 2M", b"Unknow"]
    ok, frames = burn()
    assert ok
    assert [(x[0][0], int.from_bytes(x[0][4:8], "big")) for x in frames] == [
        (0x99, 0), (0x99, 0x20000), (0x62, 0), (0x62, 0x10000),
        (0x62, 0x20000), (0x62, 0x30000), (0x9a, 0), (0x9a, 0x20000)]
    assert b"".join(x[3] for x in frames[2:6]) == fixture(b"TEST", 0x40000)
    for i in range(1, 9):
        ok, done = burn(failure_at=i)
        assert not ok and len(done) == i
    assert not burn(bad_checksum=True)[0]
    writer_cycles()
    print("Native C tests passed, including 8051 cart bus models")


def compare(exe, extra):
    from original import reference_data, request
    from replay_original import prepare
    seed = reference_data(exe)
    images = [(code.decode(), fixture(code)) for code in (b"TEST", b"DSGB", b"ZZZZ")]
    if extra:
        rom = extra.read_bytes()
        gap = (-len(rom)) % 0x20000
        images.append(("user-supplied ROM", rom + bytes(gap)))
    for name, data in images:
        rc, actual = prep(data, seed)
        expected = prepare(exe, data)
        assert rc == 1 and actual == expected, (
            name, next((hex(i) for i, (a, b) in enumerate(zip(actual, expected))
                        if a != b), None))
        _, same = prep(actual, seed)
        assert prepare(exe, same) == same
        print(f"{name}: all {len(data):,} bytes match original x86")
    _, frames = burn()
    tests = [
        (0, 0x40572c, (0,), b""),
        (1, 0x40572c, (0x20000,), b""),
        (3, 0x4054e0, (0x10000, 0x10000, 0x01001000), b""),
        (6, 0x405590, (0,), b"\x00\xff"),
        (7, 0x405590, (0x20000,), b"\x00\xff"),
    ]
    for index, pc, args, reply in tests:
        packet, mask, count, _ = frames[index]
        [(observed, inbound, count_x86)] = request(exe, pc, args, reply)
        assert bool(inbound) == (packet[0] == 0x9a)
        assert count == count_x86
        assert all(a == b for i, (a, b) in enumerate(zip(packet, observed))
                   if mask & (1 << i)), (packet, observed)
    print("Five erase/program/verify requests match every initialized x86 byte")
    writer_cycles(exe)
    print("Three original 8051 routines match the C cart bus trace")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--exe", type=Path)
    p.add_argument("--rom", type=Path)
    args = p.parse_args()
    unit()
    if args.exe:
        compare(args.exe.read_bytes(), args.rom)
