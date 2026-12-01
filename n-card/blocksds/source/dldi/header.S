#include <nds/arm9/dldi_asm.h>
#include "dldi_header.h"

/* The patcher finds this header and relocates the callback addresses. The
 * SDK linker exports the section bounds used by the patcher and loader. */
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
    @ Start/end pairs describe the image, glue, GOT, and zero-filled workspace.
    .word __text_start
    .word __data_end
    .word __glue_start
    .word __glue_end
    .word __got_start
    .word __got_end
    .word __bss_start
    .word __bss_end

    @ Use the same callback ABI on ARM9 and on ARM7 when the host owns Slot-1 there.
    .ascii DRIVER_IOTYPE
    .word DRIVER_FEATURES | FEATURE_ARM7_CAPABLE
    .word DLDI_Startup
    .word DLDI_IsInserted
    .word DLDI_ReadSectors
    .word DLDI_WriteSectors
    .word DLDI_ClearStatus
    .word DLDI_Shutdown

    .if (. - nrio_header) != 0x80
    .error "Expected a 128-byte DLDI header"
    .endif
