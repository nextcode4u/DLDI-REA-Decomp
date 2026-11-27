"""Reference inputs and isolated x86 calls. Never loads the PE as a program."""
from hashlib import sha256
from struct import pack, unpack_from

DSFLASH2_SHA256 = "24ee34db7a3944d3eaf3880c90732098dd28c02c7d7505d596d3404eaab7d38a"

SEED_OFF = 0xce438
SEED_SIZE = 0x1048


def reference_data(exe):
    if sha256(exe).hexdigest() != DSFLASH2_SHA256:
        raise ValueError("Expected the archived 0.3Z executable")
    return exe[SEED_OFF:SEED_OFF + SEED_SIZE]


def request(exe, function, args, result=b""):
    """Intercept the transfer wrapper at 0x4052a8 after building a request."""
    reference_data(exe)
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_EIP, UC_X86_REG_ESP

    pe, = unpack_from("<I", exe, 0x3c)
    count, = unpack_from("<H", exe, pe + 6)
    opt, = unpack_from("<H", exe, pe + 20)
    base, = unpack_from("<I", exe, pe + 52)
    size, = unpack_from("<I", exe, pe + 80)
    vm = Uc(UC_ARCH_X86, UC_MODE_32)
    vm.mem_map(base, (size + 0xfff) & ~0xfff)
    for i in range(count):
        _, va, raw, at = unpack_from("<4I", exe, pe + 24 + opt + i * 40 + 8)
        if raw:
            vm.mem_write(base + va, exe[at:at + raw])

    stack, stop, handle = 0x02200000, 0x03000000, 0x01000000
    vm.mem_map(handle, 0x40000)
    vm.mem_map(stack - 0x10000, 0x10000)
    vm.mem_map(stop, 0x1000)
    vm.mem_write(handle, bytes(4))
    vm.mem_write(stack - 0x10000, b"\xa5" * 0x10000)
    vm.reg_write(UC_X86_REG_ESP, stack - 0x100)
    vm.mem_write(stack - 0x100, pack("<" + "I" * (2 + len(args)), stop, handle, *args))
    frames = []

    def capture(uc, pc, insn_size, opaque):
        sp = uc.reg_read(UC_X86_REG_ESP)
        target, _, req = unpack_from("<3I", uc.mem_read(sp, 12))
        cb, = uc.mem_read(req, 1)
        direction, length, data = unpack_from("<BxxII", uc.mem_read(req + 0x11, 11))
        frames.append((bytes(uc.mem_read(req + 1, cb)), direction, length))
        if direction and result:
            uc.mem_write(data, result)
        uc.reg_write(UC_X86_REG_EAX, 1)
        uc.reg_write(UC_X86_REG_ESP, sp + 4)
        uc.reg_write(UC_X86_REG_EIP, target)

    vm.hook_add(UC_HOOK_CODE, capture, begin=0x4052a8, end=0x4052a8)
    vm.emu_start(function, stop, count=100000)
    if vm.reg_read(UC_X86_REG_EIP) != stop:
        raise ValueError("Original packet routine did not complete")
    return frames
