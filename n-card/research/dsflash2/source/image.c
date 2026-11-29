#include "dsflash2.h"
#include <string.h>

/* The original stores each table word little endian, including the P array. */
struct schedule { uint32_t word[DSFLASH2_TABLE_BYTES / 4]; };

static uint32_t load32(const uint8_t *p)
{
    return p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 |
           (uint32_t)p[3] << 24;
}

static void store32(uint8_t *p, uint32_t x)
{
    for (unsigned i = 0; i < 4; ++i)
        p[i] = (uint8_t)(x >> (8 * i));
}

static void store16(uint8_t *p, uint16_t x)
{
    p[0] = (uint8_t)x;
    p[1] = (uint8_t)(x >> 8);
}

static uint16_t crc16(const uint8_t *p, size_t n)
{
    uint16_t crc = 0xffff;
    while (n--) {
        crc ^= *p++;
        for (unsigned b = 0; b < 8; ++b)
            crc = (uint16_t)((crc >> 1) ^ ((crc & 1) ? 0xa001 : 0));
    }
    return crc;
}

/* 0x406470 and 0x4064cc. The x86 routine writes its two outputs swapped
 * relative to a textbook left/right Blowfish call. */
static void encrypt(const struct schedule *s, uint32_t *first, uint32_t *second)
{
    const uint32_t *box = s->word + 18;
    uint32_t left = *first, right = *second;
    for (unsigned round = 0; round < 16; ++round) {
        uint32_t x = left ^ s->word[round];
        uint32_t f = box[x >> 24] + box[256 + ((x >> 16) & 255)];
        f = (f ^ box[512 + ((x >> 8) & 255)]) + box[768 + (x & 255)];
        left = right ^ f;
        right = x;
    }
    *second = left ^ s->word[16];
    *first = right ^ s->word[17];
}

static void apply_key(struct schedule *s, uint32_t key[3])
{
    encrypt(s, &key[2], &key[1]);
    encrypt(s, &key[1], &key[0]);
    for (unsigned i = 0; i < 18; ++i) {
        uint32_t x = key[i & 1];
        s->word[i] ^= (x >> 24) | ((x >> 8) & 0xff00) |
                      ((x << 8) & 0xff0000) | (x << 24);
    }
    uint32_t first = 0, second = 0;
    for (unsigned i = 0; i < DSFLASH2_TABLE_BYTES / 4; i += 2) {
        encrypt(s, &first, &second);
        s->word[i] = first;
        s->word[i + 1] = second;
    }
}

static void level2(struct schedule *s, const uint8_t *seed, uint32_t code,
                   uint32_t key[3])
{
    for (unsigned i = 0; i < DSFLASH2_TABLE_BYTES / 4; ++i)
        s->word[i] = load32(seed + 4 * i);
    key[0] = code;
    key[1] = code >> 1;
    key[2] = code << 1;
    apply_key(s, key);
    apply_key(s, key);
}

static void encrypt_area_word(const struct schedule *s, uint8_t *p)
{
    uint32_t second = load32(p), first = load32(p + 4);
    encrypt(s, &first, &second);
    store32(p, second);
    store32(p + 4, first);
}

static void encrypt_secure_area(uint8_t *area, const uint8_t *seed, uint32_t code)
{
    struct schedule s;
    uint32_t key[3];
    level2(&s, seed, code, key);
    key[1] <<= 1;
    key[2] >>= 1;
    apply_key(&s, key);
    for (unsigned i = 8; i < 0x800; i += 8)
        encrypt_area_word(&s, area + i);
    memcpy(area, "encryObj", 8);
    encrypt_area_word(&s, area);
    level2(&s, seed, code, key);
    encrypt_area_word(&s, area);
}

enum dsflash2_result dsflash2_prepare(uint8_t *image, size_t size,
                                     const uint8_t *seed)
{
    /* x86 checks 0x4800 but copies a full 0x4000 at 0x4000. The native
     * reconstruction requires the full extent rather than reading past EOF. */
    if (!image || size < 0x8000 || load32(image + 0x20) < 0x4000)
        return DSFLASH2_REJECTED;
    uint8_t *area = image + 0x4000;
    uint32_t a = load32(area), b = load32(area + 4);
    if (!a && !b)
        return DSFLASH2_REJECTED;
    if (a != 0xe7ffdeff || b != 0xe7ffdeff)
        return DSFLASH2_PASSTHROUGH;
    if (!seed)
        return DSFLASH2_REJECTED;

    uint32_t code = load32(image + 0xc);
    encrypt_secure_area(area, seed, code);
    struct schedule s;
    uint32_t key[3];
    level2(&s, seed, code, key);

    memset(image + 0x200, 0, 0xe00);
    uint32_t random = code * UINT32_C(0x015a4e35) + 1;
    for (size_t i = 0x1000; i < 0x4000; ++i) {
        random = random * UINT32_C(0x015a4e35) + 1;
        image[i] = (uint8_t)(random >> 16);
    }
    for (unsigned i = 0; i < 18; ++i)
        store32(image + 0x1000 + 4 * i, s.word[i]);
    for (unsigned i = 0; i < 1024; ++i)
        store32(image + 0x2000 + 4 * i, s.word[18 + i]);
    image[0x13] = 0;
    store32(image + 0x60, 0x00586000);
    store32(image + 0x64, 0x001808f8);
    store16(image + 0x6c, crc16(area, 0x4000));
    store16(image + 0x6e, 0x051e);
    store32(image + 0x78, 0);
    store32(image + 0x7c, 0);
    store16(image + 0x15c, crc16(image + 0xc0, 0x9c));
    store16(image + 0x15e, crc16(image, 0x15e));
    return DSFLASH2_PREPARED;
}
