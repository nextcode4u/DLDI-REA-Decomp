"""Exercise the linked driver's real ROMCTRL polling and failure paths."""
from pathlib import Path
import ctypes as c
import struct
import sys

from unicorn import UC_HOOK_CODE

from test_format_roundtrip import Driver, BUFFER, formatted_nand

CTRL = 0x040001A4
CMD = 0x040001A8
DATA = 0x04100010
BUSY = 1 << 31
READY = 1 << 23


def test(elf, library):
    nand, report, base = formatted_nand(library, 128, 0x40000)
    arm = Driver(elf, nand, library, 0x2500F1EC, base, 128, armv4t=True)
    u = arm.cpu
    transfer = 0
    words = 0
    cut_read = nand_busy = bulk_stuck = False
    write_words = 128
    spare_stop = 0
    spare_frames = 0
    ready_delay = 0
    inter_word_delay = 0
    ready_wait = 0
    nand_wait = 0
    stuck = True
    read_payload = (0x12345678,) * 128
    commands = []
    stream = []
    io_regs = bytearray(0x1000)

    def io_write(uc, offset, size, value, state):
        nonlocal transfer, words, spare_frames, ready_wait
        if offset != CTRL - 0x04000000:
            io_regs[offset:offset+size] = value.to_bytes(size, "little")
            return
        transfer = value
        start = CMD - 0x04000000
        frame = bytes(io_regs[start:start+8])
        commands.append(frame)
        ready_wait = ready_delay if transfer in (0xa1000000, 0xe1000008) else 0
        if transfer == 0xa1000000:
            words = 5 if cut_read else 128
        elif transfer == 0xe1000008:
            words = write_words
        elif frame.startswith(b"\xd1\x44"):
            spare_frames += 1
            words = int(spare_frames != spare_stop)
        else:
            words = 1

    def io_read(uc, offset, size, state):
        nonlocal ready_wait
        if offset == CTRL - 0x04000000:
            if bulk_stuck and transfer in (0xa1000000, 0xe1000008):
                return BUSY
            if ready_wait:
                ready_wait -= 1
                return BUSY
            return BUSY if stuck else (BUSY | READY) if words else 0
        return int.from_bytes(io_regs[offset:offset+size], "little")

    def data_read(uc, offset, size, state):
        nonlocal words, nand_wait, ready_wait
        assert offset == DATA - 0x04100000 and size == 4 and words > 0
        words -= 1
        if transfer == 0xa1000000:
            ready_wait = inter_word_delay if words else 0
            return read_payload[(5 if cut_read else 128) - words - 1]
        if commands[-1][0] == 0xc2 and (nand_busy or nand_wait):
            if nand_wait:
                nand_wait -= 1
            return 0
        return 0x80808080

    def data_write(uc, offset, size, value, state):
        nonlocal words, ready_wait
        assert offset == DATA - 0x04100000 and size == 4 and words > 0
        stream.append(value)
        words -= 1
        ready_wait = inter_word_delay if words else 0

    u.mmio_map(0x04000000, 0x1000, io_read, None, io_write, None)
    u.mmio_map(0x04100000, 0x1000, data_read, None, data_write, None)
    assert not arm.call("nrio_wait_card_data", limit=24000000)
    assert arm.word("nrio_bus_fault")
    stuck = False
    assert arm.call("nrio_startup") and not arm.word("nrio_bus_fault")
    u.hook_del(arm.hooks["nrio_read_nand_sector"])
    assert arm.call("nrio_read_sectors", 0, 1, BUFFER)
    assert bytes(u.mem_read(BUFFER, 512)) == struct.pack("<I", 0x12345678) * 128

    cut_read = True
    assert not arm.call("nrio_read_sectors", 1, 1, BUFFER)
    assert arm.word("nrio_bus_fault") and not arm.word("nrio_sector_capacity")
    before = len(commands)
    assert not arm.call("nrio_read_sectors", 1, 1, BUFFER)
    assert not arm.call("nrio_write_sectors", 1, 1, BUFFER)
    assert len(commands) == before
    assert arm.call("nrio_startup") and arm.word("nrio_sector_capacity") == report.sectors

    # Test the real write FIFO, leaving the simulated high-level allocator in
    # place. A short transfer must never get a NAND program-confirm command.
    u.hook_del(arm.hooks["nrio_write_nand_sector_with_ecc"])
    write_words = 5
    commands.clear()
    u.mem_write(BUFFER, b"\x42"*512)
    assert not arm.call("nrio_write_sectors", 0, 1, BUFFER)
    assert arm.word("nrio_bus_fault") and len(stream) == 5
    assert not any(cmd.startswith(b"\xd1\x61\x10") for cmd in commands)
    assert not any(op == "program" for op, page in arm.mutations)

    assert arm.call("nrio_startup")
    write_words = 128
    stream.clear()
    u.hook_del(arm.hooks["nrio_write_nand_sector_raw"])
    payload = bytes(i & 255 for i in range(512))
    u.mem_write(BUFFER, payload)
    arm.call("nrio_set_nand_address", base)
    arm.call("nrio_write_nand_sector_raw", BUFFER, 0)
    assert not arm.word("nrio_bus_fault")
    assert b"".join(struct.pack("<I", w) for w in stream) == payload[1:] + b"\xff"

    # The good path must tolerate a delayed first FIFO word and stream the
    # exact sector bytes plus ECC. The FIFO gets the first byte in the
    # command, the rest in data words, and one final padding byte.
    ecc = BUFFER + 520
    payload = bytes((i * 29 + (i >> 3)) & 255 for i in range(512))
    u.mem_write(BUFFER, payload + b"\xff" * 8)
    ready_delay = 7
    inter_word_delay = 2
    commands.clear()
    stream.clear()
    arm.call("nrio_write_nand_sector_with_ecc", BUFFER, 0, ecc)
    assert not arm.word("nrio_bus_fault")
    assert [cmd[7] for cmd in commands if cmd[0] == 0xd3] == [payload[0]]
    assert b"".join(struct.pack("<I", word) for word in stream) == payload[1:] + b"\xff"
    assert bytes(u.mem_read(ecc, 3)) == arm.ecc(payload)
    ready_delay = 0

    # Execute the real read-with-ECC path too, not the simulated flash hook.
    # Count instructions with ready FIFO data. This measures CPU work in the
    # test model, not the wait states or throughput of a physical cartridge.
    u.hook_del(arm.hooks.pop("nrio_read_nand_sector_with_ecc"))
    cut_read = False
    read_payload = struct.unpack("<128I", payload)
    u.mem_write(BUFFER - 4, b"left" + bytes(512) + b"rght")
    ready_delay = 7
    arm.call("nrio_read_nand_sector_with_ecc", BUFFER, 0, ecc)
    assert not arm.word("nrio_bus_fault")
    assert bytes(u.mem_read(BUFFER - 4, 520)) == b"left" + payload + b"rght"
    assert bytes(u.mem_read(ecc, 3)) == arm.ecc(payload)
    ready_delay = 0
    inter_word_delay = 0

    for fn, args in (
        ("nrio_read_nand_sector", (BUFFER, 0)),
        ("nrio_read_nand_sector_with_ecc", (BUFFER, 0, ecc)),
        ("nrio_write_nand_sector_with_ecc", (BUFFER, 0, ecc)),
    ):
        ticks = 0

        def count_instruction(*_):
            nonlocal ticks
            ticks += 1

        hook = u.hook_add(UC_HOOK_CODE, count_instruction)
        try:
            arm.call(fn, *args)
        finally:
            u.hook_del(hook)
        assert not arm.word("nrio_bus_fault")
        print(f"{fn}: {ticks} instructions for a ready FIFO sector")

    # The ARM FIFO build uses exactly 512 source bytes. Put them at the
    # end of the mapped buffer, with inaccessible memory after the sector.
    if "nrio_fifo_write" in arm.symbols:
        from test_format_roundtrip import STOP
        tail = STOP + 0x30000 - 512
        u.mem_write(tail, payload)
        stream.clear()
        arm.call("nrio_write_nand_sector_with_ecc", tail, 0, ecc)
        assert not arm.word("nrio_bus_fault")
        assert b"".join(struct.pack("<I", word) for word in stream) == payload[1:] + b"\xff"
        assert bytes(u.mem_read(ecc, 3)) == arm.ecc(payload)
        # Raw writes can take an unaligned buffer as well.
        u.mem_write(BUFFER + 1, payload)
        stream.clear()
        arm.call("nrio_write_nand_sector_raw", BUFFER + 1, 0)
        assert not arm.word("nrio_bus_fault")
        assert b"".join(struct.pack("<I", word) for word in stream) == payload[1:] + b"\xff"

    if "nrio_fifo_write" in arm.symbols:
        # Unlike an early BUSY clear, this must run the bulk poll budget out.
        bulk_stuck = True
        u.mem_write(ecc, b"xxx")
        arm.call("nrio_read_nand_sector_with_ecc", BUFFER, 0, ecc, limit=24000000)
        assert arm.word("nrio_bus_fault") and not arm.word("nrio_sector_capacity")
        assert bytes(u.mem_read(ecc, 3)) == b"xxx"
        bulk_stuck = False
        transfer = 0

    arm.hook("nrio_read_nand_sector_with_ecc", lambda: arm.read_sector(ecc=True))

    if "--check-fifo-ecc" in sys.argv:
        # ECC is affine over XOR. The zero vector plus all single-bit
        # vectors exercise each parity contribution independently.
        from random import Random
        rng = Random(0)
        vectors = [bytes(512), b"\xff" * 512]
        vectors.extend((1 << i).to_bytes(512, "little") for i in range(4096))
        vectors.extend(rng.randbytes(512) for _ in range(64))
        for data in vectors:
            u.mem_write(BUFFER, data)
            arm.call("nrio_fifo_ecc", BUFFER, ecc)
            assert bytes(u.mem_read(ecc, 3)) == arm.ecc(data)
        print(f"ARM FIFO ECC matches the reference for all {len(vectors)} vectors.")

    if "--direct-aligned-write" in sys.argv:
        # Exercise the public callback, not just the inner FIFO. Assert
        # aligned input really reaches the FIFO without the bounce copy.
        from test_format_roundtrip import STOP
        tail = STOP + 0x30000 - 512
        buffers = []
        fn = arm.addr("nrio_write_nand_sector_with_ecc") & ~1
        def record_buffer(*_):
            buffers.append((arm.arg(0), len(stream), len(commands)))

        observe = u.hook_add(UC_HOOK_CODE, record_buffer, begin=fn, end=fn)
        try:
            for source, expected in ((tail, tail), (BUFFER + 1, arm.addr("nrio_scratch"))):
                assert arm.call("nrio_startup")
                u.mem_write(source, payload)
                stream.clear()
                commands.clear()
                buffers.clear()
                assert arm.call("nrio_write_sectors", 0, 1, source)
                matches = [(data_at, cmd_at) for addr, data_at, cmd_at in buffers if addr == expected]
                assert len(matches) == 1
                data_at, cmd_at = matches[0]
                frame = next(cmd for cmd in commands[cmd_at:] if cmd[0] == 0xd3)
                assert frame[7] == payload[0]
                words_sent = stream[data_at:data_at+128]
                assert struct.pack("<128I", *words_sent) == payload[1:] + b"\xff"
        finally:
            u.hook_del(observe)

    # Aborting at the first or last word is still a short transfer and must
    # prevent a later attempt to issue program-confirm for that page.
    u.hook_del(arm.hooks.pop("nrio_finish_nand_write"))
    for count in (0, 127):
        assert arm.call("nrio_startup")
        arm.call("nrio_set_nand_address", base)
        commands.clear()
        stream.clear()
        write_words = count
        arm.call("nrio_write_nand_sector_with_ecc", BUFFER, 0, ecc)
        assert arm.word("nrio_bus_fault") and len(stream) == count
        before = len(commands)
        arm.call("nrio_finish_nand_write", BUFFER)
        assert len(commands) == before
        assert not any(cmd.startswith(b"\xd1\x61\x10") for cmd in commands)
    write_words = 128
    assert arm.call("nrio_startup")
    arm.call("nrio_set_nand_address", base)

    # The spare read arms 16 one-word transactions after page setup.
    # Count the real path without losing the simulator hook for remount.
    u.hook_del(arm.hooks.pop("nrio_read_nand_spare"))
    commands.clear()
    spare_ticks = [0]

    def count_spare(*_):
        spare_ticks[0] += 1

    hook = u.hook_add(UC_HOOK_CODE, count_spare)
    arm.call("nrio_read_nand_spare", BUFFER)
    u.hook_del(hook)
    assert not arm.word("nrio_bus_fault")
    assert bytes(u.mem_read(BUFFER, 64)) == struct.pack("<I", 0x80808080) * 16
    assert [frame[0] for frame in commands] == [0xd1, 0xd1, 0xd1, 0xc2] + [0xd0] * 16
    assert [frame[:3] for frame in commands[:3]] == [
        bytes((0xd1, 0x61, 0x00)), bytes((0xd1, 0x55, 0x00)),
        bytes((0xd1, 0x61, 0x30)),
    ]
    print(f"nrio_read_nand_spare: {spare_ticks[0]} instructions for ready replies")
    arm.hook("nrio_read_nand_spare", arm.read_spare)

    # Exercise the real page-finalize path. The round-trip harness mocks
    # it, so it would miss a compiler clobbering the spare cursor in LR.
    spare = bytes(i ^ 0x55 for i in range(64))
    u.mem_write(BUFFER, spare)
    for fn in ("nrio_finish_nand_write", "nrio_write_nand_spare"):
        if fn not in arm.symbols:  # The standalone spare writer can be GC'd.
            continue
        if fn in arm.hooks:
            u.hook_del(arm.hooks[fn])
        commands.clear()
        nand_wait = 3
        arm.call(fn, BUFFER, limit=1000000)
        written = b"".join(cmd[2:6] for cmd in commands if cmd.startswith(b"\xd1\x44"))
        assert written == spare, (fn, len(written))
        confirms = [i for i, cmd in enumerate(commands) if cmd.startswith(b"\xd1\x61\x10")]
        assert len(confirms) == 1
        assert sum(cmd.startswith(b"\xd1\x44") for cmd in commands[:confirms[0]]) == 16
        assert not arm.word("nrio_bus_fault")

    # Losing the last spare reply must suppress program-confirm entirely.
    commands.clear()
    spare_frames = 0
    spare_stop = 16
    arm.call("nrio_finish_nand_write", BUFFER)
    assert spare_frames == 16 and arm.word("nrio_bus_fault")
    assert not any(cmd.startswith(b"\xd1\x61\x10") for cmd in commands)
    spare_stop = 0
    assert arm.call("nrio_startup")

    nand_busy = True
    commands.clear()
    arm.call("nrio_wait_nand")
    assert arm.word("nrio_bus_fault")
    assert len(commands) == 8192
    print("Slot-1 fault checks passed: stuck busy, short FIFO, ECC and spare streams, no partial commit, and startup retry.")


if __name__ == "__main__":
    library = c.CDLL(str(Path(sys.argv[2]).resolve()))
    library.udisk_payload_ecc.argtypes = [c.c_char_p, c.c_void_p]
    library.udisk_payload_ecc.restype = None
    test(Path(sys.argv[1]), library)
