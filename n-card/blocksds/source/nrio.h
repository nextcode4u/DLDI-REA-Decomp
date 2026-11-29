#ifndef NRIO_H
#define NRIO_H

#include <nds/card.h>

/* Separate routine sections allow the linker to drop unused functions. */
#define NRIO_ROUTINE(offset) __attribute__((section(".nrio." #offset)))

#endif
