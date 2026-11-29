# Standalone BlocksDS NRIO DLDI

This folder contains the full modern read/write N-Card driver. Copy or extract
the entire folder, including `source/`. It builds with BlocksDS and the
Wonderful toolchain only. The original r20 sources and nrioTool’s embedded
driver are separate.

```sh
make
```

The output is `build/nrio.dldi`. The Makefile uses `BLOCKSDS` and
`WONDERFUL_TOOLCHAIN` in their normal SDK locations by default. Override them
if your SDK lives elsewhere. `ARM_NONE_EABI_PATH` can point directly at the
compiler's bin directory. Use `make V=1` for the full build commands or
`make clean` to remove generated files.

The driver uses modern libnds Slot-1 register names directly. The driver
routines are C. Assembly supplies the DLDI header, legacy diagnostic strings,
and the ARM divide-by-zero return stub. No r20 sources are linked.

The writable driver fits a 16 KiB DLDI reservation, including its BSS workspace.
The driver code and its internal references are position-independent. Patchers
only relocate the header and clear BSS. They do not scan for pointers using
`FIX_ALL`, `FIX_GOT`, or `FIX_GLUE`.

Patch a fresh application with a slot of at least 16 KiB. For example,
`dldipatch patch build/nrio.dldi app.nds` or
`dlditool build/nrio.dldi app.nds`. The tested dlditool can warn about an
undersized slot and still patch it, so check the application's slot size.

The original 16 KiB driver used `FIX_ALL`. With stock pre-Calico hbmenu v0.9.0,
the tested dldipatch left internal pointers unpatched. The current driver
starts and reads the FAT boot sector in emulation with either patcher. This
does not confirm the cause of the reported hang on hardware.

If you have the full repository checkout, run `make test` from this folder.
The tests need a host C compiler, Python with Unicorn, mtools, and `readelf`.
Override `HOST_CC`, `PYTHON`, or `READELF` as needed. The normal build does
not require those tests or tools.

The host tests emulate the relocated driver for file writes, deletes, and remounts with both erase-block geometries. A separate test checks data, ECC, spare bytes, and aborts before program-confirm. Apache Thunder confirmed file copies and homebrew launches in GM9Nrio with the position-independent 16 KiB driver. The separate trace build also completed buffered sequential writes on hardware. [Benchmark results and buffer setting](bench/README.md#hardware-results).

There is one regular 16 KiB binary for both older ARM9 loaders and
ARM7-based loaders such as Calico. The block table is checked for aliases
in 4096-block windows to fit the smaller stack. Larger maps take more
than one validation pass at startup, and each pass must match the map
fingerprints from the first. Host tests cover startup, unaligned reads
and writes, and cross-zone aliases while reserving stack space for the
caller.

Apache Thunder confirmed the same low-stack driver on hardware in both
setups. Prepatched Calico hbmenu 0.11.0 mounted the cart and launched GM9i,
where a copied file had a matching SHA-1. Directly patched pre-expansion
GM9i (`e0e517d`) also passed file-copy tests and launched the benchmark.
The benchmark ran as usual after setting the C buffer.

The Pico Launcher follow-up moves the validation bitmap and sector bounce
buffers to a shared 520-byte workspace inside the same 16 KiB slot. The
emulated callbacks fit a 512-byte stack with 128 bytes left for the
caller. The build patches into stock Pico Launcher v1.3.0 at the expected
ARM7 address. This verifies the patch and driver tests, not Pico Launcher
or Pico Loader behavior on a physical N-Card.

For benchmark write errors, see the [first failure diagnostic](bench/README.md).
`make TRACE=1` builds the separate instrumented driver.
