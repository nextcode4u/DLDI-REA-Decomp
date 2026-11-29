#ifndef NRIO_H
#define NRIO_H

#ifdef NRIO_BLOCKSDS
#include <nds/card.h>
#include "../../blocksds/card-compat.h"
#else
#include <nds.h>
#endif

/* The linker sorts these sections in original binary order. */
#define NRIO_ROUTINE(offset) __attribute__((section(".nrio." #offset)))

#endif
