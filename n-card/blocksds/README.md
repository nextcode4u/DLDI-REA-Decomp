# BlocksDS build

This builds the modern unified read/write N-Card DLDI from the same driver source as the [r20 build](../r20/). Use r20 if you need an exact match to the original. The BlocksDS build does not change the DLDI embedded in nrioTool.

From `n-card/`, run:

```sh
make -C blocksds
make -C blocksds test
```

The driver is `blocksds/build/nrio.dldi`. The Makefile uses `BLOCKSDS` and `WONDERFUL_TOOLCHAIN` in their normal SDK locations by default. Override them if your SDK lives elsewhere. `ARM_NONE_EABI_PATH` can point directly at the compiler bin directory, including its trailing slash. Host tests need a C compiler, Python with Unicorn, mtools, and `readelf`. Override `HOST_CC`, `PYTHON`, or `READELF` as needed.

The build uses the modern libnds Slot-1 register names, the compiler's native global offset table, and a 32 KiB DLDI reservation. `FIX_ALL` relocates compiler-generated pointers outside the GOT as well. The BSS workspace is cleared when patched and is not part of the output file. The modern build includes the write-cursor fix Apache Thunder verified in his devkitARM port.

For desktop patching, use `dlditool blocksds/build/nrio.dldi app.nds`.
The `dldipatch` shipped with the tested BlocksDS v1.25.0 installation
reported success but left internal pointers at their old addresses.
`dlditool` relocated the pointers and cleared the BSS in the same test.
This finding is about the desktop patcher, not the BlocksDS compiler or
its on-console loader.

The host tests emulate the relocated driver for file writes, deletes, and remounts with both erase-block geometries. A separate test checks data, ECC, spare bytes, and aborts before program-confirm. A physical-cart test of this specific BlocksDS build is still pending.
