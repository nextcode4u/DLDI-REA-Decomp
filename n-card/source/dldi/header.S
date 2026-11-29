.section .nrio.header, "a", %progbits
.global nrio_header
nrio_header:
    .word 0xbf8da5ed
    .asciz " Chishm"
    .byte 1                  @ DLDI version
    .byte 15                 @ Reserved size is 32 KiB
    .ifdef NRIO_USE_NATIVE_GOT
    .byte 0x09               @ Relocate all pointers, including compiler veneers
    .else
    .byte 0x0e               @ Relocate glue and GOT, then clear BSS
    .endif
    .byte 0                  @ Application allocation is filled by the patcher

.ifdef NRIO_EXPERIMENTAL
    .asciz "NRIO Experimental Read Only"
.else
    .asciz "NAND FLASH CARD LIBFATNRIO"
.endif
    .space 0x40 - (. - nrio_header)
    .word nrio_header
    .word __bss_start
    .word __glue_start
    .word __glue_start
    .ifdef NRIO_USE_NATIVE_GOT
    .word __got_start
    .else
    .word nrio_got
    .endif
    .word __got_end
    .word __bss_start
    .word __bss_end

    .ascii "NRIO"
.ifdef NRIO_EXPERIMENTAL
    .word 0x21               @ Slot-1, read only
.else
    .word 0x23               @ Slot-1, readable and writable
.endif
    .word nrio_startup
    .word nrio_is_inserted
    .word nrio_read_sectors
    .word nrio_write_sectors
    .word nrio_clear_status
    .word nrio_shutdown
