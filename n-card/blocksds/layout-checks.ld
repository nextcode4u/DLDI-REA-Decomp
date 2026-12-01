/* Keep the SDK's section layout. Check the requirements of this driver. */
ASSERT(nrio_header == __text_start, "DLDI header must start the image")
ASSERT(__dldi_header_driver_size == 14, "Expected a 16 KiB DLDI slot")
ASSERT(__dldi_header_fix_flags == 8, "NRIO must use FIX_BSS only")
ASSERT(__data_end == __bss_start, "Unexpected gap before DLDI BSS")
ASSERT(DEFINED(__nrio_resident_save) || __bss_end + 512 <= __text_start + 16384,
       "Leave a 512-byte sector for the default FAT cache")
ASSERT(DEFINED(nrio_bench_trace) ? nrio_bench_trace == __text_start + 0x80 : 1,
       "Benchmark trace must follow the DLDI header")
ASSERT(DEFINED(nrio_preview_header) ? nrio_preview_header == __text_start + 0x80 : 1,
       "Pico preview must follow the DLDI header")
