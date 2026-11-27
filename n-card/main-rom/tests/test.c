#include "ncard_boot.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

struct trace {
    unsigned transfers, writes, sent;
    bool fail;
    uint32_t handoff;
};
static void put(uint8_t *byte, uint32_t v) {
    for (unsigned i = 0; i < 4; ++i) byte[i] = v >> (8 * i);
}
static bool transfer(void *context, const uint8_t frame[8], uint32_t ctl,
                     uint8_t *buffer, size_t bytes)
{
    struct trace *t = context;
    const unsigned step = t->transfers++;
    if (!step) {
        assert(frame[0] == 0x66 && ctl == 0xa7586000 && bytes == 4);
        return !t->fail;
    }
    if (step <= 3) {
        static const uint8_t expected[][8] = {
            {0xc1, 0x0d, 0x21}, {0xc1, 0x0f, 0xb0}, {0xc1, 0x10, 0x83}
        };
        assert(!memcmp(frame, expected[step - 1], 8));
        assert(ctl == 0xa7020000 && bytes == 4);
        return true;
    }
    assert(frame[0] == 0xb7 && ctl == (0xa0000000 | t->handoff) && bytes == 512);
    memset(buffer, 0, bytes);
    if (step == 4) {
        put(buffer + 0x20, 0x4000); put(buffer + 0x28, 0x02010000); put(buffer + 0x2c, 0x208);
        put(buffer + 0x30, 0x8800); put(buffer + 0x38, 0x03800000); put(buffer + 0x3c, 0x40);
    } else {
        const unsigned addr[3] = {0x4000, 0x4200, 0x8800};
        assert((uint32_t)((unsigned)frame[3] << 8 | frame[4]) == addr[step - 5]);
    }
    return true;
}
static bool load(void *context, uint32_t addr, const uint8_t *data, size_t bytes)
{
    struct trace *t = context;
    const unsigned addresses[] = {0x027ffe00, 0x02010000, 0x02010200, 0x03800000};
    const size_t sizes[] = {0x170, 0x200, 8, 0x40};
    assert(addr == addresses[t->writes] && bytes == sizes[t->writes] && data);
    ++t->writes;
    return true;
}
static void signal(void *context, uint32_t address, uint32_t word)
{
    struct trace *t = context;
    assert(t->writes == 4 && address == NCARD_HANDOFF_ADDR && word == t->handoff);
    ++t->sent;
}
static bool next(void *ctx, uint32_t cluster, uint32_t *value)
{
    if (ctx) *value = cluster;
    else *value = cluster == 2 ? 5 : 0x0fffffff;
    return true;
}
static bool physical(void *ctx, uint32_t sector, uint32_t *value)
{
    (void)ctx;
    *value = sector * 512 + 0x400000;
    return true;
}
static bool remap(void *ctx, uint32_t logical, uint32_t *value)
{
    (void)ctx;
    if (logical != 1) return false;
    *value = 4;
    return true;
}
struct cpu_log { unsigned regs, stacks, stores; bool copied, relocated; };
static void cp15(void *ctx, unsigned crn, unsigned crm, unsigned op2, uint32_t value)
{
    struct cpu_log *cpu = ctx;
    if (!cpu->regs) assert(crn == 1 && crm == 0 && op2 == 0 && value == 0x2078);
    if (cpu->regs == 18) assert(crn == 1 && value == (0x2078 | 0x51005));
    ++cpu->regs;
}
static void store(void *ctx, uint32_t address, uint32_t value, unsigned bytes)
{
    struct cpu_log *cpu = ctx;
    if (!cpu->stores) assert(address == 0x04000208 && value == 0x0208 && bytes == 2);
    if (cpu->stores == 3)
        assert(cpu->relocated && address == 0x023207a4 && value == 0x023ff000 && bytes == 4);
    ++cpu->stores;
}
static void stack(void *ctx, unsigned mode, uint32_t value)
{
    struct cpu_log *cpu = ctx;
    static const unsigned modes[] = {0x12, 0x13, 0x1f};
    static const uint32_t values[] = {0x00803e00, 0x00803f00, 0x00803d00};
    assert(mode == modes[cpu->stacks] && value == values[cpu->stacks]);
    ++cpu->stacks;
}
static bool copy(void *ctx, uint32_t dst, uint32_t src, uint32_t count)
{
    struct cpu_log *cpu = ctx;
    assert(cpu->stacks == 3 && dst == 0x02320000 && src == 0x02000000 && count == 0x20000);
    return cpu->copied = true;
}
static void relocate(void *ctx, uint32_t entry)
{
    struct cpu_log *cpu = ctx;
    assert(cpu->copied && entry == 0x023200fc);
    cpu->relocated = true;
}
static uint32_t read_control(void *ctx)
{
    (void)ctx;
    return 0x2078;
}
int main(void)
{
    struct cpu_log cpu = {0};
    const struct ncard_cpu_model startup = {&cpu, cp15, store, stack, copy, relocate, read_control};
    assert(ncard_arm9_bootstrap(&startup));
    assert(cpu.regs == 19 && cpu.stacks == 3 && cpu.stores == 4 && cpu.relocated);
    struct trace t = {.handoff = NCARD_HANDOFF_19};
    struct ncard_boot_bus bus = {&t, transfer, load, signal};
    assert(ncard_arm9_load_next(&bus, 0x10830000, NCARD_HANDOFF_19));
    assert(t.transfers == 8 && t.writes == 4 && t.sent == 1);
    t = (struct trace){.handoff = NCARD_HANDOFF_11};
    assert(ncard_arm9_load_next(&bus, 0x10830000, NCARD_HANDOFF_11) && t.sent == 1);
    t = (struct trace){.fail = true, .handoff = NCARD_HANDOFF_19};
    assert(!ncard_arm9_load_next(&bus, 0x10830000, NCARD_HANDOFF_19) && !t.sent);
    assert(!ncard_arm7_handoff_ready(NCARD_HANDOFF_19, NCARD_HANDOFF_11));
    assert(ncard_arm7_handoff_ready(NCARD_HANDOFF_19, NCARD_HANDOFF_19));
    assert(ncard_arm7_entry_address() == NCARD_ARM7_ENTRY_ADDR);

    uint32_t map[3], words[3], type;
    size_t used;
    struct ncard_file_chain chain = {NULL, next, physical, 32, 64, 5};
    assert(ncard_plan_file_map(&chain, 2, 0x8001, map, 3, &used));
    assert(used == 3 && map[0] == 0x404000 && map[1] == 0x408000 && map[2] == 0x41c000);
    chain.context = &t;
    assert(!ncard_plan_file_map(&chain, 2, 0x8001, map, 3, &used) && !used);
    const struct ncard_ftl_view ftl = {NULL, remap, 64, 256, 0x400000, 512};
    assert(ncard_ftl_address(&ftl, 33, &type) && type == 0x484200);
    assert(!ncard_ftl_address(&ftl, 512, &type));
    assert(ncard_map_select_words(0x12345000, words));
    assert(words[0] == 0x07120000 && words[1] == 0x08340000 && words[2] == 0x09500000);
    ncard_xmenu_save_words(4, words);
    assert(words[0] == 0x0b740000 && words[1] == 0x0c330000);
    ncard_xmenu_save_words(1, words);
    assert(words[0] == 0x0b600000 && words[1] == 0x0c000000);
    const uint8_t db[] = {'D','E','M','O',2,0,0,0};
    assert(ncard_savetype_lookup(db, sizeof(db), (const uint8_t *)"DEMO", &type) && type == 2);
    puts("Main ROM and XMenu model tests passed");
}
