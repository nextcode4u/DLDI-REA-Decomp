#include "state.h"
#include "ftl.h"
#include "mapping.h"
#include "../card/bus.h"
#include "geometry.h"

#ifdef NRIO_RETAIL_PREVIEW
bool nrio_preview_ambiguous;
#endif

bool nrio_ftl_init(u32 mode)
{
    u32 id, previous = 0;
    struct nrio_geometry geometry;
    nrio_sector_capacity = 0;
    nrio_cached_logical_page = ~0u;
    nrio_bus_fault = 0;
#ifdef NRIO_RETAIL_PREVIEW
    nrio_preview_ambiguous = false;
#endif
    for (unsigned attempt = 0; attempt < 4; ++attempt) {
        if (!nrio_read_nand_id(&id) || !nrio_decode_geometry(id, &geometry)) {
            previous = 0;
            continue;
        }
        if (id == previous)
            return nrio_init_nand_geometry(geometry.pages_per_block << 11, geometry.data_blocks,
                                           geometry.reserved_bytes, mode) == 0;
        previous = id;
    }
    return false;
}
