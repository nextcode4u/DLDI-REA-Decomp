#include <assert.h>
#include "../source/ftl/zone_math.h"

int main(void)
{
    for (uint32_t block = 0; block <= UINT16_MAX; ++block) {
        uint32_t zone = nrio_zone_for_block(block);
        assert(zone == block / NRIO_BLOCKS_PER_ZONE);
        assert(nrio_block_in_zone(block, zone) == block % NRIO_BLOCKS_PER_ZONE);
    }
    for (uint8_t block = 0; block < NRIO_BLOCKS_PER_ZONE; ++block)
        assert(nrio_next_block_in_zone(block) == (block + 1) % NRIO_BLOCKS_PER_ZONE);
    return 0;
}
