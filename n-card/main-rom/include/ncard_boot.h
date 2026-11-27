#ifndef NCARD_BOOT_H
#define NCARD_BOOT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { NCARD_SECTOR = 512, NCARD_HEADER_COPY = 0x170 };
#define NCARD_HANDOFF_ADDR UINT32_C(0x027ffe60)
#define NCARD_ARM7_ENTRY_ADDR UINT32_C(0x027ffe34)
#define NCARD_HANDOFF_19 UINT32_C(0x1918027e)
#define NCARD_HANDOFF_11 UINT32_C(0x1118027e)

struct ncard_boot_bus {
    void *context;
    bool (*transfer)(void *context, const uint8_t command[8], uint32_t control,
                     uint8_t *words, size_t bytes);
    bool (*load)(void *context, uint32_t destination, const uint8_t *bytes, size_t count);
    void (*handoff)(void *context, uint32_t shared_address, uint32_t word);
};

struct ncard_cpu_model {
    void *context;
    void (*cp15)(void *, unsigned crn, unsigned crm, unsigned op2, uint32_t value);
    void (*write)(void *, uint32_t address, uint32_t value, unsigned bytes);
    void (*stack)(void *, unsigned mode, uint32_t address);
    bool (*copy)(void *, uint32_t dst, uint32_t src, uint32_t bytes);
    void (*relocate)(void *, uint32_t entry);
    uint32_t (*read_control)(void *);
};
bool ncard_arm9_bootstrap(const struct ncard_cpu_model *);

uint32_t ncard_le32(const uint8_t *);
void ncard_command(uint8_t frame[8], uint8_t opcode, uint32_t address, uint16_t argument);
bool ncard_arm9_load_next(const struct ncard_boot_bus *, uint32_t card_type, uint32_t handoff_word);
bool ncard_arm7_handoff_ready(uint32_t seen, uint32_t expected);
uint32_t ncard_arm7_entry_address(void);

enum { NCARD_MAP_CHUNK = 0x4000, NCARD_MAP_MAX = 0x10000 / 4 };
struct ncard_file_chain {
    void *context;
    bool (*next)(void *, uint32_t cluster, uint32_t *next);  /* 0x0fffffff = end */
    bool (*physical)(void *, uint32_t volume_sector, uint32_t *absolute_byte_address);
    uint32_t data_start_sector, sectors_per_cluster, max_cluster;
};
bool ncard_plan_file_map(const struct ncard_file_chain *, uint32_t cluster, uint32_t bytes,
                         uint32_t *map, size_t capacity, size_t *used);
struct ncard_ftl_view {
    void *context;
    bool (*block_lookup)(void *, uint32_t logical_block, uint32_t *physical_block);
    uint32_t pages_per_block, logical_bias_sectors, physical_base, volume_sectors;
};
bool ncard_ftl_address(const struct ncard_ftl_view *, uint32_t volume_sector, uint32_t *address);
bool ncard_map_select_words(uint32_t physical_address, uint32_t words[3]);
void ncard_xmenu_save_words(unsigned selector, uint32_t words[2]);
bool ncard_savetype_lookup(const uint8_t *sdb, size_t bytes, const uint8_t game_code[4],
                          uint32_t *database_type);

#endif
