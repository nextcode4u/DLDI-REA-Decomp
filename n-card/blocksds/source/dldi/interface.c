#include "../ftl/state.h"
#include "../ftl/ftl.h"
#include "iointerface.h"
#include "../ftl/geometry.h"

#ifdef NRIO_BENCH_TRACE
#include "bench_trace.h"

volatile struct nrio_bench_trace nrio_bench_trace
    __attribute__((section(".crt0"), used)) = {
        .magic = NRIO_TRACE_MAGIC, .version = NRIO_TRACE_VERSION,
        .nand_status = NRIO_TRACE_NO_STATUS
    };
unsigned nrio_trace_nand_status;
#endif

enum { SECTOR_SHIFT = 9 };

bool DLDI_IsInserted(void)
{
    return true;
}

bool DLDI_ClearStatus(void)
{
    return true;
}

bool DLDI_Shutdown(void)
{
    nrio_sector_capacity = 0;
    return true;
}

bool DLDI_WriteSectors(u32 sector, u32 count, const void *buffer)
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
#elif defined(NRIO_RETAIL_SAVE)
    if (!buffer || !nrio_byte_range(sector, count, nrio_sector_capacity, &offset, &bytes))
        return false;
    const u32 block_sectors = (u32)nrio_pages_per_block * 4;
    if (!block_sectors) return false;
    const u8 *next = buffer;
    while (count) {
        /* Do not let a pending write move into an inactive zone cache. */
        u32 span = block_sectors - ((sector + nrio_sector_base) & (block_sectors - 1));
        if (span > count) span = count;
        const u32 size = span << SECTOR_SHIFT;
        if (!nrio_ftl_write(offset, next, size) || nrio_flush_block() || nrio_bus_fault) {
            nrio_latch_bus_fault();
            return false;
        }
        next += size;
        offset += size;
        sector += span;
        count -= span;
    }
    return true;
#else
    return buffer && nrio_byte_range(sector, count, nrio_sector_capacity, &offset, &bytes) &&
           nrio_ftl_write(offset, buffer, bytes);
#endif
}

bool DLDI_ReadSectors(u32 sector, u32 count, void *buffer)
{
    u32 offset, bytes;
    if (!buffer || !nrio_byte_range(sector, count, nrio_sector_capacity, &offset, &bytes)) return false;
    if ((u32)buffer & 3) {
        const u8 *aligned = (const u8 *)nrio_scratch;
        u8 *dest = buffer;
        for (u32 i = 0; i < count; ++i) {
            nrio_ftl_read(offset, (u32)aligned, 512);
            if (!nrio_sector_capacity) return false;
            for (unsigned b = 0; b < 512; ++b) *dest++ = aligned[b];
            offset += 512;
        }
    } else nrio_ftl_read(offset, (u32)buffer, bytes);
    return nrio_sector_capacity != 0;
}

extern u32 __bss_start[], __bss_end[];

bool DLDI_Startup(void)
{
    // A fresh mount must not reuse mapping or pending-write state from
    // an earlier session in the same process.
    for (u32 *p = __bss_start; (uintptr_t)p < (uintptr_t)__bss_end; ++p)
        *p = 0;
    return nrio_ftl_init(0);
}

#ifdef NRIO_RETAIL_SAVE
/* NRSP v1: return logical sector bias, erase span, and accessible LBAs. */
bool nrio_retail_save_geometry(u32 *geometry)
{
    if (!geometry || !nrio_sector_capacity || nrio_bus_fault) return false;
    geometry[0] = nrio_sector_base;
    geometry[1] = (u32)nrio_pages_per_block << 2;
    geometry[2] = nrio_sector_capacity;
    return true;
}
#endif
