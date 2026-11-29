.section .nrio.strings, "a", %progbits
.global mftl_sectors
mftl_sectors:
    .asciz "mftl_sectors"
    .balign 4, 0
.global mftl_spare
mftl_spare:
    .asciz "mftl_spare"
    .balign 4, 0
.global mftl_blocktab
mftl_blocktab:
    .asciz "mftl_blocktab"
    .balign 4, 0
.global mftl_freetab
mftl_freetab:
    .asciz "mftl_freetab"
    .balign 4, 0
.global mftl_freeptr
mftl_freeptr:
    .asciz "mftl_freeptr"
    .balign 4, 0

/* Match libgcc's default divide-by-zero return value without an absolute
 * ARM-to-Thumb veneer. The division helpers call this in ARM state. */
.section .text.__aeabi_idiv0, "ax", %progbits
.arm
.balign 4
.global __aeabi_idiv0
.hidden __aeabi_idiv0
.type __aeabi_idiv0, %function
__aeabi_idiv0:
    bx lr
.size __aeabi_idiv0, . - __aeabi_idiv0
