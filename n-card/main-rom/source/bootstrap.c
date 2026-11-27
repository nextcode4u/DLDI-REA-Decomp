#include "ncard_boot.h"

/* Semantic reconstruction of the reset and relocated setup code. These
   operations need platform support. Never call them on an active console
   from an ordinary C stack: setup replaces mappings and mode stacks. */
bool ncard_arm9_bootstrap(const struct ncard_cpu_model *cpu)
{
    if (!cpu || !cpu->cp15 || !cpu->write || !cpu->stack || !cpu->copy ||
        !cpu->relocate || !cpu->read_control) return false;
    cpu->write(cpu->context, 0x04000208, 0x0208, 2);
    cpu->write(cpu->context, 0x04000210, 0x0208, 2);
    cpu->write(cpu->context, 0x04000212, 0x0208, 2);

    cpu->cp15(cpu->context, 1, 0, 0, 0x00002078);
    cpu->cp15(cpu->context, 7, 5, 0, 0);   /* Invalidate I-cache. */
    cpu->cp15(cpu->context, 7, 6, 0, 0);   /* Invalidate D-cache. */
    cpu->cp15(cpu->context, 7, 10, 4, 0);  /* Drain write buffer. */
    cpu->cp15(cpu->context, 9, 1, 0, 0x0080000a);
    const uint32_t regions[8] = {
        0x04000033, 0x0200002b, 0x037f801d, 0x08000035,
        0x0080001b, 0x0000001d, 0xffff001d, 0x0240002b,
    };
    for (unsigned i = 0; i < 8; ++i) cpu->cp15(cpu->context, 6, i, 0, regions[i]);
    cpu->cp15(cpu->context, 2, 0, 0, 0x42);
    cpu->cp15(cpu->context, 2, 0, 1, 0x42);
    cpu->cp15(cpu->context, 5, 0, 3, 0x36636333);
    cpu->cp15(cpu->context, 5, 0, 2, 0x36333333);
    cpu->stack(cpu->context, 0x12, 0x00803e00);
    cpu->stack(cpu->context, 0x13, 0x00803f00);
    cpu->stack(cpu->context, 0x1f, 0x00803d00);

    if (!cpu->copy(cpu->context, 0x02320000, 0x02000000, 0x20000)) return false;
    cpu->relocate(cpu->context, 0x023200fc);
    cpu->cp15(cpu->context, 3, 0, 0, 6);
    cpu->cp15(cpu->context, 1, 0, 0, cpu->read_control(cpu->context) | 0x00051005);
    /* The stock snapshot has empty optional copy and BSS ranges. */
    cpu->write(cpu->context, 0x023207a4, 0x023ff000, 4);
    return true;
}
