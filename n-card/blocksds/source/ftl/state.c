#include "state.h"

/* Preserve word alignment for transfer buffers. Narrow scalar state uses
 * natural alignment, since this port does not depend on the r20 layout. */
#define WORD_ALIGNED __attribute__((aligned(4)))

u32 nrio_nand_address WORD_ALIGNED;
u16 nrio_block_count;
u8 nrio_zero_pending_logical;
u8 nrio_physical_block_cursor;
const u8 *nrio_write_buffer WORD_ALIGNED;
u8 nrio_first_cache_free[64] WORD_ALIGNED;
u32 nrio_sector_capacity WORD_ALIGNED;
u8 nrio_new_sector_request;
u32 *nrio_physical_block_table WORD_ALIGNED;
u32 nrio_logical_block_index WORD_ALIGNED;
u8 nrio_second_pending_logical;
u16 nrio_first_cached_zone;
u8 nrio_first_pending_logical;
u16 nrio_zone_count;
u16 nrio_current_zone;
u8 nrio_old_physical_block;
u8 nrio_second_cache_mapping[64] WORD_ALIGNED;
u8 nrio_pending_page_count;
u8 nrio_zero_pending_pages;
u8 *nrio_free_block_table WORD_ALIGNED;
u32 nrio_nand_data_base WORD_ALIGNED;
u8 nrio_first_old_physical;
u8 nrio_initialize_zone_zero;
u8 nrio_pages_per_block;
u8 nrio_zone_free_cursor[0x100] WORD_ALIGNED;
u32 nrio_first_cache_physical[64] WORD_ALIGNED;
u8 nrio_spare[0x40] WORD_ALIGNED;
u8 nrio_nonzero_zone_active;
u32 nrio_current_sector WORD_ALIGNED;
u8 nrio_sector_in_current_page;
u16 nrio_zone_index;
u32 nrio_zone_zero_physical[64] WORD_ALIGNED;
u8 nrio_second_pending_pages;
u8 nrio_zero_pending_physical;
u32 nrio_second_cache_physical[64] WORD_ALIGNED;
u8 nrio_second_old_physical;
u8 nrio_block_in_current_zone;
u32 nrio_sector_base WORD_ALIGNED;
u8 *nrio_read_buffer WORD_ALIGNED;
u8 nrio_second_cache_free[64] WORD_ALIGNED;
u16 nrio_page_buffer[1024] WORD_ALIGNED;
u8 nrio_first_cache_mapping[64] WORD_ALIGNED;
u8 nrio_page_in_current_block;
u8 *nrio_logical_block_map WORD_ALIGNED;
u8 nrio_page_in_block_mask;
u16 nrio_second_cached_zone;
u8 nrio_second_pending_physical;
u8 nrio_zone_zero_mapping[64] WORD_ALIGNED;
u8 nrio_zero_old_physical;
u8 nrio_sector_in_page;
u8 nrio_zone_zero_free[64] WORD_ALIGNED;
u32 nrio_sector_count WORD_ALIGNED;
u8 nrio_sectors_per_block_shift;
u8 nrio_pending_physical_block;
u8 nrio_first_pending_pages;
u8 nrio_pending_logical_block;
u8 nrio_second_cache_active;
u8 nrio_first_pending_physical;
u32 nrio_block_table_address WORD_ALIGNED;

u32 nrio_cached_logical_page;

u32 nrio_zone_map_fingerprints[256];
u32 nrio_bus_fault;
u32 nrio_scratch[130];
