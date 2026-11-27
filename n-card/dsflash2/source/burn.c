#include "dsflash2.h"

size_t dsflash2_rounded_size(size_t n)
{
    const size_t mask = DSFLASH2_ERASE_BYTES - 1;
    return !n || n > UINT32_MAX - mask ? 0 : (n + mask) & ~mask;
}

const char *dsflash2_save_label(unsigned item_type)
{
    switch (item_type) {
    case 1: return "EEPROM 4K";
    case 2: return "EEPROM 64K";
    case 3: return "FLASH 2M";
    default: return "Unknow";
    }
}

static void store_be32(uint8_t *p, uint32_t n)
{
    for (unsigned i = 0; i < 4; ++i)
        p[i] = (uint8_t)(n >> (24 - 8 * i));
}

static int request(dsflash2_exchange exchange, void *ctx, uint8_t opcode,
                   uint32_t offset, size_t size, const uint8_t *out,
                   uint8_t *reply)
{
    struct dsflash2_request r = {
        .bytes = { opcode }, .offset = offset, .transfer_size = size,
        .out = out, .input = reply != 0,
    };
    store_be32(r.bytes + 4, offset);
    r.defined_mask = 0x0f1;
    if (opcode == 0x62) {
        store_be32(r.bytes + 8, (uint32_t)size);
        r.defined_mask |= 0xf00;
    } else if (opcode == 0x9a) {
        r.defined_mask |= 0x002;
    }
    return exchange(ctx, &r, reply);
}

int dsflash2_replay_burn(const uint8_t *image, size_t size,
                         dsflash2_exchange exchange, void *ctx)
{
    if (!image || !exchange || !size || dsflash2_rounded_size(size) != size)
        return 0;

    /* Mock the three address loops, after USB connection and writer setup. */
    for (size_t off = 0; off < size; off += DSFLASH2_ERASE_BYTES)
        if (!request(exchange, ctx, 0x99, (uint32_t)off, 0, 0, 0))
            return 0;
    for (size_t off = 0; off < size; off += DSFLASH2_TRANSFER_BYTES)
        if (!request(exchange, ctx, 0x62, (uint32_t)off, DSFLASH2_TRANSFER_BYTES,
                     image + off, 0))
            return 0;
    for (size_t off = 0; off < size; off += DSFLASH2_ERASE_BYTES) {
        uint8_t sum = 0, reply[2];
        for (size_t i = 0; i < DSFLASH2_ERASE_BYTES; ++i)
            sum = (uint8_t)(sum + image[off+i]);
        if (!request(exchange, ctx, 0x9a, (uint32_t)off, sizeof(reply), 0, reply) ||
            reply[0] != sum)
            return 0;
    }
    return 1;
}
