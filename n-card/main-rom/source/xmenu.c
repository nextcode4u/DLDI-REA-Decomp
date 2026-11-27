#include "ncard_boot.h"

#include <string.h>

/* A read-only, bounded version of the mapping loops at 0x02006194 and
   0x02009754 in the archived XMenu. Physical translation belongs to
   the mounted cart FTL, not the FAT chain walker. */
bool ncard_plan_file_map(const struct ncard_file_chain *chain, uint32_t cluster, uint32_t bytes,
                        uint32_t *map, size_t capacity, size_t *used)
{
    if (!used) return false;
    *used = 0;
    if (!chain || !chain->next || !chain->physical || !map || !bytes ||
        chain->sectors_per_cluster < 32 || chain->sectors_per_cluster % 32 ||
        chain->max_cluster >= UINT32_C(0x0ffffff7)) return false;
    const size_t needed = (bytes - 1) / NCARD_MAP_CHUNK + 1;
    if (needed > capacity || needed > NCARD_MAP_MAX) return false;
    /* 16K entries max. Bound traversal by file size and reject loops. */
    uint32_t visited[NCARD_MAP_MAX];
    size_t mapped = 0, visits = 0;
    while (mapped < needed) {
        if (cluster < 2 || cluster > chain->max_cluster) return false;
        for (size_t i = 0; i < visits; ++i)
            if (visited[i] == cluster) return false;
        visited[visits++] = cluster;
        uint64_t sector = (uint64_t)(cluster - 2) * chain->sectors_per_cluster +
                          chain->data_start_sector;
        for (uint32_t i = 0; i < chain->sectors_per_cluster && mapped < needed; i += 32) {
            uint32_t address;
            if (sector + i > UINT32_MAX ||
                !chain->physical(chain->context, (uint32_t)(sector + i), &address) ||
                address % NCARD_MAP_CHUNK) return false;
            map[mapped++] = address;
        }
        if (mapped < needed && !chain->next(chain->context, cluster, &cluster)) return false;
    }
    *used = mapped;
    return true;
}

/* Arithmetic after the stock XMenu FTL lookup at 0x02012134.
   The lookup callback stands in for the cached zone and bad-block map. */
bool ncard_ftl_address(const struct ncard_ftl_view *ftl, uint32_t sector, uint32_t *address)
{
    if (!ftl || !ftl->block_lookup || !address || sector >= ftl->volume_sectors ||
        (ftl->pages_per_block != 64 && ftl->pages_per_block != 128) ||
        ftl->logical_bias_sectors > UINT32_MAX - sector) return false;
    const uint32_t relative = sector + ftl->logical_bias_sectors;
    const uint32_t page = relative / 4;
    uint32_t block;
    if (!ftl->block_lookup(ftl->context, page / ftl->pages_per_block, &block))
        return false;
    const uint64_t physical_page = (uint64_t)block * ftl->pages_per_block +
                                   page % ftl->pages_per_block;
    const uint64_t physical = (physical_page * 4 + relative % 4) * 512 + ftl->physical_base;
    if (physical > UINT32_MAX) return false;
    *address = (uint32_t)physical;
    return true;
}

bool ncard_map_select_words(uint32_t address, uint32_t words[3])
{
    if (!words || (address & 0xfffu)) return false;
    words[0] = UINT32_C(0x07000000) | (address >> 24) << 16;
    words[1] = UINT32_C(0x08000000) | ((address >> 16) & 0xff) << 16;
    words[2] = UINT32_C(0x09000000) | ((address >> 8) & 0xf0) << 16;
    return true;
}

/* First pair selected by the switch at 0x0200985c. The game's path may
   send a second pair at 0x0200995c after save-file setup. These are
   observed selector values, not a claim about physical save sizes. */
void ncard_xmenu_save_words(unsigned selector, uint32_t words[2])
{
    if (selector == 1) {
        words[0] = UINT32_C(0x0b600000);
        words[1] = UINT32_C(0x0c000000);
    } else if (selector == 3 || selector == 4) {
        words[0] = UINT32_C(0x0b740000);
        words[1] = UINT32_C(0x0c330000);
    } else {
        words[0] = UINT32_C(0x0b6b0000);
        words[1] = UINT32_C(0x0c200000);
    }
}

bool ncard_savetype_lookup(const uint8_t *sdb, size_t bytes, const uint8_t game_code[4],
                          uint32_t *database_type)
{
    if (!sdb || !game_code || !database_type || bytes % 8) return false;
    for (size_t i = 0; i < bytes; i += 8) {
        if (memcmp(sdb + i, game_code, 4)) continue;
        const uint32_t type = ncard_le32(sdb + i + 4);
        if (type > 4) return false;
        *database_type = type;
        return true;
    }
    return false;
}
