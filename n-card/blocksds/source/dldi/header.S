#include <nds/arm9/dldi_asm.h>
#include "dldi_header.h"

.section .crt0, "a", %progbits
.balign 4
.global _start
.global nrio_header
_start:
nrio_header:
    .word 0xbf8da5ed
    .asciz " Chishm"
    .byte 1                  @ DLDI version
    .byte __dldi_header_driver_size
    .byte __dldi_header_fix_flags
    .byte 0                  @ Application allocation is filled by the patcher

    .asciz DRIVER_NAME
    .space 0x40 - (. - nrio_header)
    .word __text_start
    .word __data_end
    .word __glue_start
    .word __glue_end
    .word __got_start
    .word __got_end
    .word __bss_start
    .word __bss_end

    .ascii DRIVER_IOTYPE
#if defined(NRIO_RETAIL_PREVIEW) || defined(NRIO_BENCH_TRACE)
    .word DRIVER_FEATURES
#else
    .word DRIVER_FEATURES | FEATURE_ARM7_CAPABLE
#endif
    .word DLDI_Startup
    .word DLDI_IsInserted
    .word DLDI_ReadSectors
    .word DLDI_WriteSectors
    .word DLDI_ClearStatus
    .word DLDI_Shutdown

    .if (. - nrio_header) != 0x80
    .error "Expected a 128-byte DLDI header"
    .endif

#ifdef NRIO_RETAIL_PREVIEW
    .global nrio_preview_header
nrio_preview_header:
    .ascii "NRMP"
    .word 1
    .word nrio_committed_nand_address - 0xbf800000
#endif

#ifdef NRIO_RETAIL_SAVE
    .ascii "NRSP"             @ Synchronous save driver, with live FTL geometry
    .word 1
    .word nrio_retail_save_geometry - 0xbf800000
#endif
