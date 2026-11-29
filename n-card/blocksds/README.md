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

The driver routines are C. Assembly supplies the DLDI header and diagnostic
strings only. The driver uses modern libnds Slot-1 register names directly.
It does not build or link any r20 sources.

The driver fits a 16 KiB DLDI reservation, including its BSS workspace.
It still supports reads and writes. The linker enforces the slot size.
`FIX_ALL` relocates compiler-generated pointers outside the GOT as well.
The BSS workspace is cleared when patched and is not part of the output file.
The modern build includes the write-cursor fix Apache Thunder verified in
his devkitARM port.

For desktop patching, use `dlditool build/nrio.dldi app.nds` with an app
that reserves at least 16 KiB. The tested dlditool warns about an undersized
slot but may still patch it.
The `dldipatch` shipped with the tested BlocksDS v1.25.0 installation
reported success but left internal pointers at their old addresses.
`dlditool` relocated the pointers and cleared the BSS in the same test.
This finding is about the desktop patcher, not the BlocksDS compiler or
its on-console loader.

If you have the full repository checkout, run `make test` from this folder.
The tests need a host C compiler, Python with Unicorn, mtools, and `readelf`.
Override `HOST_CC`, `PYTHON`, or `READELF` as needed. The normal build does
not require those tests or tools.

The host tests emulate the relocated driver for file writes, deletes, and remounts with both erase-block geometries. A separate test checks data, ECC, spare bytes, and aborts before program-confirm. A physical-cart test of this specific BlocksDS build is still pending.
