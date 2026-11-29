#ifndef NRIO_H
#define NRIO_H

#include <nds/card.h>

/* Driver symbols are local to this image. Hidden declarations let ARM GCC
 * use PC-relative references rather than pointers in a GOT. */
#pragma GCC visibility push(hidden)

/* Separate routine sections allow the linker to drop unused functions. */
#define NRIO_ROUTINE(offset) __attribute__((section(".nrio." #offset)))

#endif
