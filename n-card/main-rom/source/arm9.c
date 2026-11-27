#include "ncard_boot.h"

/* ARM9 0x02000378 and 0x02000488 use the same address byte order.
   In the B7 loop bytes 5 and 6 receive the running offset's low byte,
   which stays zero because the loop advances by 0x200. */
void ncard_command(uint8_t frame[8], uint8_t op, uint32_t address, uint16_t arg)
{
    frame[0] = op;
    frame[1] = address >> 24;
    frame[2] = address >> 16;
    frame[3] = address >> 8;
    frame[4] = address;
    frame[5] = arg >> 8;
    frame[6] = arg;
    frame[7] = 0;
}

uint32_t ncard_le32(const uint8_t *b)
{
    return b[0] | (uint32_t)b[1] << 8 | (uint32_t)b[2] << 16 | (uint32_t)b[3] << 24;
}

static bool read_rom(const struct ncard_boot_bus *bus, uint32_t source,
                     uint32_t destination, uint32_t bytes, uint32_t control, uint8_t *header)
{
    if (bytes && (source > UINT32_MAX - (bytes - 1) ||
                  destination > UINT32_MAX - (bytes - 1))) return false;
    uint8_t sector[NCARD_SECTOR], frame[8];
    while (bytes) {
        const uint32_t copied = bytes < sizeof(sector) ? bytes : sizeof(sector);
        ncard_command(frame, 0xb7, source, 0);
        if (!bus->transfer(bus->context, frame, control, sector, sizeof(sector)))
            return false;
        if (!bus->load(bus->context, destination, sector, copied)) return false;
        if (header)
            for (uint32_t i = 0; i < copied; ++i) header[i] = sector[i];
        source += copied;
        destination += copied;
        bytes -= copied;
    }
    return true;
}

/* Cartridge-visible logic of ARM9 0x020005EC, omitting the DS CPU bootstrap.
   The 0x66 helper at 0x0200043C writes only command byte zero in the original.
   The remaining command bytes are latched state, not inputs consumed here.
   The old code trusts the next header and waits indefinitely on Slot-1. The
   callbacks and integer bounds here are deliberate host-side guardrails. */
bool ncard_arm9_load_next(const struct ncard_boot_bus *bus, uint32_t card_type,
                          uint32_t handoff_word)
{
    if (!bus || !bus->transfer || !bus->load || !bus->handoff ||
        (handoff_word != NCARD_HANDOFF_19 && handoff_word != NCARD_HANDOFF_11)) return false;
    uint8_t header[NCARD_HEADER_COPY], frame[8], reply[4];
    ncard_command(frame, 0x66, 0, 0);
    if (!bus->transfer(bus->context, frame, UINT32_C(0xa7586000), reply, sizeof(reply)))
        return false;
    const uint32_t mode[] = {UINT32_C(0x0d210000), UINT32_C(0x0fb00000), card_type};
    for (unsigned i = 0; i < sizeof(mode) / sizeof(mode[0]); ++i) {
        ncard_command(frame, 0xc1, mode[i], 0);
        if (!bus->transfer(bus->context, frame, UINT32_C(0xa7020000), reply, sizeof(reply)))
            return false;
    }
    const uint32_t control = UINT32_C(0xa0000000) | handoff_word;
    if (!read_rom(bus, 0, UINT32_C(0x027ffe00), sizeof(header), control, header)) return false;
    if (!read_rom(bus, ncard_le32(header + 0x20), ncard_le32(header + 0x28),
                  ncard_le32(header + 0x2c), control, NULL)) return false;
    if (!read_rom(bus, ncard_le32(header + 0x30), ncard_le32(header + 0x38),
                  ncard_le32(header + 0x3c), control, NULL)) return false;
    bus->handoff(bus->context, NCARD_HANDOFF_ADDR, handoff_word);
    return true;
}
