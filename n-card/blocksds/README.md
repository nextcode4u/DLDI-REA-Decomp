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

The host tests emulate the relocated driver for file writes, deletes, and remounts with both erase-block geometries. A separate test checks data, ECC, spare bytes, and aborts before program-confirm. A physical-cart test of this specific BlocksDS build is still pending.
