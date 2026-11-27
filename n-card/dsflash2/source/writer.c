#include "dsflash2.h"

/* 8051 entry 0x14a1 writes equal bytes, 0x14a5 takes separate bytes.
 * Port 0 retains the last byte on the eighth clock.
 * Entry 0x155e reads two bytes after the addressed 0x00 command. */
static int cycle_word(dsflash2_cart_cycle cycle, void *ctx, uint32_t address,
                      uint8_t first, uint8_t second)
{
    const uint8_t command[8] = {
        0x87, (uint8_t)(address >> 24), (uint8_t)(address >> 16),
        (uint8_t)(address >> 8), (uint8_t)address, first, second, second,
    };
    return cycle(ctx, command, 0);
}

static int wait_ready(dsflash2_cart_cycle cycle, void *ctx, uint32_t address,
                      unsigned limit)
{
    const uint8_t command[8] = {
        0, (uint8_t)(address >> 24), (uint8_t)(address >> 16),
        (uint8_t)(address >> 8), (uint8_t)address,
        (uint8_t)address, (uint8_t)address, (uint8_t)address,
    };
    while (limit--) {
        uint8_t status[2] = {0};
        if (!cycle(ctx, command, status))
            return 0;
        if (status[0] & 0x80)
            return 1;
    }
    return 0;
}

int dsflash2_writer_erase(dsflash2_cart_cycle cycle, void *ctx,
                           uint32_t address, int clear_after,
                           unsigned poll_limit)
{
    if (!cycle || !poll_limit)
        return 0;
    /* Writer 0x198b and 0x165a perform two different erase sequences. */
    uint8_t setup = clear_after ? 0x20 : 0x60;
    if (!cycle_word(cycle, ctx, address, setup, setup) ||
        !cycle_word(cycle, ctx, address, 0xd0, 0xd0) ||
        !wait_ready(cycle, ctx, address, poll_limit))
        return 0;
    return !clear_after ||
           (cycle_word(cycle, ctx, address, 0x50, 0x50) &&
            cycle_word(cycle, ctx, address, 0xff, 0xff));
}

int dsflash2_writer_program_word(dsflash2_cart_cycle cycle, void *ctx,
                                  uint32_t address, uint8_t first,
                                  uint8_t second, unsigned poll_limit)
{
    /* Writer 0x1933. Byte arguments are in Port-0 clock order. */
    return cycle && poll_limit &&
           cycle_word(cycle, ctx, address, 0x40, 0x40) &&
           cycle_word(cycle, ctx, address, first, second) &&
           wait_ready(cycle, ctx, address, poll_limit);
}
