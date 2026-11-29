OUTPUT_ARCH(arm)
ENTRY(nrio_header)

MEMORY {
    dldi (rwx) : ORIGIN = 0xbf800000, LENGTH = 16K
}
PHDRS {
    driver PT_LOAD FLAGS(7);
}
SECTIONS {
    .header : { KEEP(*(.nrio.header)) } >dldi :driver
    .bench_trace : { KEEP(*(.nrio.bench_trace)) } >dldi :driver
    .text : {
        *(SORT_BY_NAME(.nrio.[0-9]*))
        *(.text .text.* .stub)
        __glue_start = .;
        *(.glue_7 .glue_7t)
    } >dldi :driver
    .rodata : { *(.nrio.strings .rodata .rodata.*) } >dldi :driver
    .got : {
        __got_start = .;
        *(.got.plt .got .got.*)
        __got_end = .;
    } >dldi :driver
    .data : {
        *(.data .data.*)
        . = ALIGN(4);
    } >dldi :driver
    .bss (NOLOAD) : {
        __bss_start = .;
        *(SORT_BY_NAME(.nrio_bss.*))
        *(.bss .bss.* COMMON)
        . = ALIGN(4);
        __bss_end = .;
    } >dldi :driver
    /DISCARD/ : { *(.ARM.exidx* .ARM.extab* .note.GNU-stack .comment) }
}
ASSERT(SIZEOF(.header) == 0x80, "Expected a 128-byte DLDI header")
ASSERT(SIZEOF(.got) == 0, "Unexpected GOT. NRIO must not need DLDI pointer scanning")
ASSERT(SIZEOF(.bench_trace) == 0 || ADDR(.bench_trace) == ORIGIN(dldi) + 0x80,
       "Bench trace must follow the DLDI header")
/* BlocksDS fatInitDefault() needs at least one sector after driver BSS. */
ASSERT(__bss_end + 0x200 <= ORIGIN(dldi) + LENGTH(dldi),
       "Leave a 512-byte sector for the default FAT cache")
