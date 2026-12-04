# DLDI REA Decomp

Nintendo DS DLDI driver reconstructions and related hardware research. Each driver has its own directory.

## N-Card NRIO

- [Build the modern read/write driver](n-card/blocksds/) with BlocksDS. This is the standalone 16 KiB driver for homebrew.
- [Reproduce the original driver](n-card/r20/) with devkitARM r20. The matching build reproduces XuluMenu’s reference binary byte for byte. The all-C reconstruction is also available and does not yet match byte for byte.
- **Diagnose, back up, or repair an N-Card** with [Apache Thunder’s nrioTool 2.0](https://github.com/ApacheThunder/nrioTool/releases/tag/2.0). Use the [raw NAND toolkit](n-card/recovery/raw-nand/) for direct physical NAND access over USB. Our [deprecated nrioTool snapshot](n-card/recovery/nrioTool/) is kept for app-specific and driver regression tests.
- [Browse the block-0 reference archive](n-card/recovery/block0-archive/) for NAND geometry, boot layouts, and restore test results.
- [Browse all N-Card builds and research](n-card/), including uDisk, the boot ROM, and the old USB writers.

## Contributors

- [Apache Thunder](https://github.com/ApacheThunder) contributed N-Card boot layout and recovery findings, the DS Linker spare-area sample, and hardware testing of the C driver, raw NAND tools, and banner-only writer.

## Developer note

This project was developed with assistance from AI language models. Some source code was generated or refined using AI, then reviewed, modified and integrated by the project author where appropriate.
