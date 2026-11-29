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
