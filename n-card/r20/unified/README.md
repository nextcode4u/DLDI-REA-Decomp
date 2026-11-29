# Unified NRIO DLDI

nrioTool's File Browser, setup actions, read-only Check Cart, and optional USB mount use the same C filesystem driver. Check Cart removes write support from its relocated copy. Startup and reads do not erase duplicate pending blocks in either mode. The standalone DLDI advertises read/write support.

Startup requires repeatable supported NAND IDs. It checks the candidate physical map's footer, addresses, and duplicate entries before enabling filesystem I/O. It can try a later candidate if an earlier one fails. When loading a zone again, it checks that the map still matches the one validated at startup. The writable mode bounds logical requests and reports failures returned by the FTL. Unknown or unvalidated NAND does not get writable access. ROMCTRL and NAND-ready waits are bounded. A transport failure disables both reads and writes until fresh startup rather than continuing an incomplete transfer. There is no new 4 GiB support.

This does not change the driver installed inside stock firmware or the separate XuluMenu application. The raw boot and spare-area tools still use physical NAND I/O rather than filesystem DLDI. The historical matching build and the earlier read-only test build remain available for comparison.

## Build and test

Use [BlocksDS](../../blocksds/) for a modern standalone build. nrioTool still embeds the verified r20 binary. From `n-card/`, the existing r20 commands are:

```sh
make DEVKITPRO=/path/to/r20-sdk UNIFIED=1
make DEVKITPRO=/path/to/r20-sdk verify
sh recovery/tests/test-format.sh
```

The host tests require a C compiler, Python with Unicorn, `mcopy`, `mdel`, and `mdir` from mtools, and ELF binutils. Set `NM` or `READELF` to override the tools used by the tests. They check format fault handling, alternate maps, duplicate entries, and write errors. The round-trip test formats simulated NAND, then uses the relocated binary to write and read back a FAT file, delete it, and verify the result after a fresh startup. It covers both erase geometries, aligned and unaligned buffers, writes across a zone boundary, and the final sector. The round-trip test simulates NAND at the I/O boundary. The fault test drives the actual Slot-1 register polling code with simulated busy and delayed FIFO readiness, and short transfers. It checks the data and ECC sent by a complete write. It also runs the real page-finish routine and checks all 64 spare bytes arrive before program confirm. A short data or spare transfer must suppress program confirm. The test catches a modern Thumb build losing the spare cursor when a call overwrites LR. The historical ARM compiler retains its original register layout. Apache Thunder verified the fixed modern devkitARM port in GodMode9i by deleting a file and making a byte-identical copy on a physical cart.

The build produces `build/unified/nrio.dldi`. The integration packages the checked-in `nrio-unified.dldi` so nrioTool builds don't require a second compiler. When refreshing that file, also update `DLDI_SHA` in `../../recovery/nrioTool/embed_bundle.py`.
