#include "ncard_boot.h"

/* The 64-byte ARM7 record clears IME and IF, then watches shared RAM.
   On the expected value it subtracts 0x2c from the handoff address and
   the load into PC jumps to the entry address stored there. The last
   eight bytes are beyond the executed instructions and literal pool. */
bool ncard_arm7_handoff_ready(uint32_t seen, uint32_t expected)
{
    return seen == expected && (expected == NCARD_HANDOFF_19 || expected == NCARD_HANDOFF_11);
}

uint32_t ncard_arm7_entry_address(void)
{
    return NCARD_HANDOFF_ADDR - 0x2c;
}
