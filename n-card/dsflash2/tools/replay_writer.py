"""Single-step the original writer's three isolated 8051 bus routines."""
from struct import unpack_from

from original import reference_data

WRITER_LENGTH_OFFSET = 0xcf508


def replay(exe, entry, address, data=(0, 0)):
    reference_data(exe)
    n, = unpack_from("<I", exe, WRITER_LENGTH_OFFSET)
    start = WRITER_LENGTH_OFFSET + 4
    code = exe[start:start + n]
    registers = bytearray(8)
    registers[4:8] = address.to_bytes(4, "big")
    direct = bytearray(256)
    direct[0x36], direct[0x37] = reversed(data)
    pc, a = entry, 0
    stack, trace, frame = [], [], []
    selected = False
    polls = 0
    reading = False
    status = iter(())

    for _ in range(2048):
        op = code[pc]
        x, y = code[pc + 1:pc + 3]
        pc += 1
        if op in (0x02, 0x12):  # LJMP / LCALL
            if op == 0x12:
                stack.append(pc + 2)
            pc = (x << 8) | y
        elif op == 0x22:  # RET
            if not stack:
                return trace
            pc = stack.pop()
        elif op == 0x00:
            pass
        elif op == 0x74:
            a, pc = x, pc + 1
        elif op == 0xe4:
            a = 0
        elif op == 0xf5:
            direct[x], pc = a, pc + 1
        elif op == 0x75:
            direct[x], pc = y, pc + 2
        elif op == 0x85:
            direct[y] = next(status) if reading and x == 0x80 else direct[x]
            pc += 2
        elif 0x88 <= op <= 0x8f:
            direct[x], pc = registers[op & 7], pc + 1
        elif 0xa8 <= op <= 0xaf:
            registers[op & 7], pc = direct[x], pc + 1
        elif 0xe8 <= op <= 0xef:
            a = registers[op & 7]
        elif op in (0xc2, 0xd2):  # CLR / SETB
            pc += 1
            if x == 0x94:  # chip select on P1.4
                selected = op == 0xc2
                if selected:
                    frame = []
                else:
                    assert len(frame) == 8
                    trace.append(bytes(frame))
                    reading = False
            elif x == 0xdd and op == 0xc2 and selected:  # falling clock
                if len(frame) < 8:
                    frame.append(direct[0x80])
                    if len(frame) == 8 and frame[0] == 0:
                        polls += 1
                        status = iter((0x80 if polls % 2 == 0 else 0, 0))
                        reading = True
        elif op == 0x30 and x == 0xe7:  # JNB ACC.7
            pc += 2
            if not (a & 0x80):
                pc += y if y < 128 else y - 256
        else:
            raise ValueError(f"Unexpected 8051 opcode {op:02x} at {pc - 1:04x}")
    raise ValueError("Original 8051 routine did not return")
