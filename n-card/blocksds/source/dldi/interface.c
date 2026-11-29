#include "../nrio.h"

extern bool nrio_ftl_write(u32 offset, const void *buffer, u32 size);
extern void nrio_ftl_read(u32 offset, u32 buffer_address, u32 size);
#include "../ftl/geometry.h"
extern bool nrio_ftl_init(u32 mode);

#ifdef NRIO_BENCH_TRACE
#include "bench_trace.h"

volatile struct nrio_bench_trace nrio_bench_trace
    __attribute__((section(".nrio.bench_trace"), used)) = {
        .magic = NRIO_TRACE_MAGIC, .version = NRIO_TRACE_VERSION,
        .nand_status = NRIO_TRACE_NO_STATUS
    };
unsigned nrio_trace_nand_status;
extern u32 nrio_bus_fault;
#endif

enum { SECTOR_SHIFT = 9 };

extern u32 nrio_sector_capacity;


NRIO_ROUTINE(1334) bool nrio_is_inserted(void)
{
    return true;
}

NRIO_ROUTINE(133c) bool nrio_clear_status(void)
{
    return true;
}

NRIO_ROUTINE(1344) bool nrio_shutdown(void)
{
    nrio_sector_capacity = 0;
    return true;
}

NRIO_ROUTINE(134c) bool nrio_write_sectors(u32 sector, u32 count, const void *buffer)
{
    u32 offset, bytes;
#ifdef NRIO_BENCH_TRACE
    const u32 capacity = nrio_sector_capacity;
    unsigned error = NRIO_TRACE_OK;
    nrio_bench_trace.calls++;
    nrio_trace_nand_status = NRIO_TRACE_NO_STATUS;
    if (!buffer || !count) error = NRIO_TRACE_ARGUMENT;
    else if (nrio_bus_fault) error = NRIO_TRACE_BUS;
    else if (!capacity) error = NRIO_TRACE_NOT_READY;
    else if (!nrio_byte_range(sector, count, capacity, &offset, &bytes)) error = NRIO_TRACE_RANGE;
    else if (!nrio_ftl_write(offset, buffer, bytes)) {
        if (nrio_bus_fault) error = NRIO_TRACE_BUS;
        else if (nrio_trace_nand_status != NRIO_TRACE_NO_STATUS) error = NRIO_TRACE_NAND;
        else error = NRIO_TRACE_FTL;
    }
    if (!error) {
        nrio_bench_trace.successes++;
        return true;
    }
    if (!nrio_bench_trace.error) {
        nrio_bench_trace.sector = sector;
        nrio_bench_trace.count = count;
        nrio_bench_trace.capacity = capacity;
        nrio_bench_trace.nand_status = nrio_trace_nand_status;
        nrio_bench_trace.error = error;
    }
    return false;
#else
    return buffer && nrio_byte_range(sector, count, nrio_sector_capacity, &offset, &bytes) &&
           nrio_ftl_write(offset, buffer, bytes);
#endif
}

NRIO_ROUTINE(1378) bool nrio_read_sectors(u32 sector, u32 count, void *buffer)
{
    u32 offset, bytes;
    if (!buffer || !nrio_byte_range(sector, count, nrio_sector_capacity, &offset, &bytes)) return false;
    if ((u32)buffer & 3) {
        u32 aligned[128];
        u8 *dest = buffer;
        for (u32 i = 0; i < count; ++i) {
            nrio_ftl_read(offset, (u32)aligned, 512);
            if (!nrio_sector_capacity) return false;
            for (unsigned b = 0; b < 512; ++b) *dest++ = ((const u8 *)aligned)[b];
            offset += 512;
        }
    } else nrio_ftl_read(offset, (u32)buffer, bytes);
    return nrio_sector_capacity != 0;
}

NRIO_ROUTINE(13a4) bool nrio_startup(void)
{
    return nrio_ftl_init(0);
}
