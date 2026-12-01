/* Keep the SDK's section layout. Check the requirements of this driver. */
/* Size and relocation flags are supplied by the SDK linker script. */
ASSERT(nrio_header == __text_start, "DLDI header must start the image")
ASSERT(__dldi_header_driver_size == 14, "Expected a 16 KiB DLDI slot")
ASSERT(__dldi_header_fix_flags == 8, "NRIO must use FIX_BSS only")
/* Keep the runtime layout contiguous, with room for one FAT cache sector. */
ASSERT(__data_end == __bss_start, "Unexpected gap before DLDI BSS")
ASSERT(__bss_end + 512 <= __text_start + 16384,
       "Leave a 512-byte sector for the default FAT cache")
