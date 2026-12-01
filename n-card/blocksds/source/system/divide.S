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
