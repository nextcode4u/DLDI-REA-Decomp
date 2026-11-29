#ifndef DSFLASH2_H
#define DSFLASH2_H
#include <stddef.h>
#include <stdint.h>

enum { DSFLASH2_TABLE_BYTES = 0x1048, DSFLASH2_ERASE_BYTES = 0x20000,
       DSFLASH2_TRANSFER_BYTES = 0x10000 };
enum dsflash2_result {
    DSFLASH2_REJECTED, DSFLASH2_PREPARED, DSFLASH2_PASSTHROUGH
};
enum dsflash2_result dsflash2_prepare(uint8_t *image, size_t size,
                                     const uint8_t *seed);
size_t dsflash2_rounded_size(size_t size);
struct dsflash2_request {
    uint8_t bytes[12];
    uint16_t defined_mask; /* Bit i marks command byte i initialized by x86. */
    uint32_t offset;
    size_t transfer_size;
    const uint8_t *out;
    int input;
};
typedef int (*dsflash2_exchange)(void *ctx, const struct dsflash2_request *request,
                                 uint8_t *reply);
int dsflash2_replay_burn(const uint8_t *image, size_t size,
                         dsflash2_exchange exchange, void *ctx);
const char *dsflash2_save_label(unsigned item_type);
/* Mock connection to the writer's Port-0 clocked command stream. */
typedef int (*dsflash2_cart_cycle)(void *ctx, const uint8_t command[8],
                                   uint8_t status[2]);
int dsflash2_writer_erase(dsflash2_cart_cycle cycle, void *ctx,
                           uint32_t address, int clear_after,
                           unsigned poll_limit);
int dsflash2_writer_program_word(dsflash2_cart_cycle cycle, void *ctx,
                                  uint32_t address, uint8_t first,
                                  uint8_t second, unsigned poll_limit);
#endif
