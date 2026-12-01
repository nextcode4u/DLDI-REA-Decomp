#include "state.h"
#include "mapping.h"
#ifdef NRIO_FAST_IO
#include "zone_math.h"
#endif
#include "../nand/page.h"
void nrio_read_sector_with_mapping(void)
{
    u32 sector = nrio_current_sector + nrio_sector_base;
    if (nrio_current_sector >> 2 != nrio_cached_logical_page) {
        u32 page = sector >> 2;
        nrio_cached_logical_page = nrio_current_sector >> 2;
        u8 page_in_block = page & nrio_page_in_block_mask;
#ifdef NRIO_FAST_IO
        u32 block = page >> nrio_sectors_per_block_shift;
        u16 zone = nrio_zone_for_block(block);
        u8 block_in_zone = nrio_block_in_zone(block, zone);
#else
        u32 block = page / nrio_pages_per_block;
        u16 zone = block / 62;
        u8 block_in_zone = block % 62;
#endif
        if (nrio_current_zone != zone) {
            nrio_current_zone = zone;
            nrio_load_zone();
            if (!nrio_sector_capacity) return;
        }

        u8 physical = nrio_logical_block_map[block_in_zone];
        if (nrio_pending_logical_block == block_in_zone) {
            if (page_in_block >= nrio_pending_page_count) {
                physical = nrio_old_physical_block;
            } else {
                nrio_select_physical_page(nrio_pending_physical_block, page_in_block);
                goto read_page;
            }
        }
        if (physical == 0xff) {
            nrio_select_physical_page(nrio_find_free_block(), 0);
        } else {
            nrio_select_physical_page(physical, page_in_block);
        }
read_page:
        nrio_page_operation(NRIO_PAGE_READ_SPARE);
    }
    nrio_sector_in_page = sector & 3;
    nrio_page_operation(NRIO_PAGE_READ_RAW_SECTOR);
}

#ifdef NRIO_RETAIL_PREVIEW
/* Private loader callback. Unlike nrio_sector_nand_address, this never
 * flushes a pending block or guesses where an unmapped block might go. */
u32 nrio_committed_nand_address(u32 sector)
{
    if (sector >= nrio_sector_capacity || nrio_preview_ambiguous) return 0;
    sector += nrio_sector_base;
    const u32 page = sector >> 2;
    const u32 block = page / nrio_pages_per_block;
    const u32 zone = block / 62u;
    const u32 in_zone = block - zone * 62u;
    if (nrio_current_zone != zone) {
        nrio_cached_logical_page = ~0u;
        nrio_current_zone = zone;
        nrio_load_zone();
        if (!nrio_sector_capacity || nrio_preview_ambiguous) return 0;
    }
    if (nrio_pending_logical_block == in_zone) return 0;
    const u8 physical = nrio_logical_block_map[in_zone];
    if (physical == 0xff) return 0;
    const u32 physical_page = nrio_physical_block_table[physical] * nrio_pages_per_block +
                              (page & nrio_page_in_block_mask);
    return nrio_nand_data_base + ((physical_page * 4 + (sector & 3)) << 9);
}
#endif
