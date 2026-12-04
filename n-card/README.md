# NRIO DLDI reconstruction

## Start here

| What you want to do | Where to go |
| --- | --- |
| Build a modern filesystem driver for homebrew | [BlocksDS](blocksds/) |
| Build or verify the original-style driver | [devkitARM r20](r20/) and the [reference binary](r20/reference/nrio.dldi) |
| Review the original all-C build and byte differences | [Compiled-from-C artifact and notes](r20/compiled-from-c/) |
| Diagnose, back up, or repair an N-Card | [Download nrioTool 2.0](https://github.com/ApacheThunder/nrioTool/releases/tag/2.0) |
| Find block-0 reference captures and restore test results | [Block-0 archive](recovery/block0-archive/) |
| Access physical NAND directly over USB | [Raw NAND recovery toolkit](recovery/raw-nand/) |
| Trace the boot ROM, uDisk, or the old USB writers | [Firmware and USB research](#firmware-and-usb-research) |

The [nrioTool snapshot in this repo](recovery/nrioTool/) is deprecated. It is kept for app-specific tests, shared regression fixtures, and historical reference. Use the [official release](https://github.com/ApacheThunder/nrioTool/releases/tag/2.0) for downloads and [Apache’s repo](https://github.com/ApacheThunder/nrioTool) for documentation and ongoing development.

## Driver reconstruction

The default build compiles all 60 N-Card driver routines from C, covering the DLDI interface, Slot-1 command transport, NAND access with ECC, and flash translation layer. The optional matching build reproduces all 19,724 bytes of XuluMenu's `nrio.dldi` using 52 C routines and eight assembly routines. Both builds use an assembly DLDI header and data tables, together with startup and division code from the historical devkitARM toolchain. [Pinned XuluMenu reference](https://github.com/ApacheThunder/XuluMenu/blob/7ceabcbc9331f84a8c4fcde38b6f60193405ee8a/nrio.dldi)

## Choose a build

- [BlocksDS](blocksds/) builds the modern read/write C driver with current libnds headers and the Wonderful toolchain. It does not use r20 or aim for a byte match.
- [devkitARM r20](r20/) keeps the historical GCC 4.1.1 builds, including the exact reference match. Existing commands run from `n-card/` still work and keep their original `build/` output paths.

The BlocksDS folder is self-contained, including its own ported C source. The historical r20 build uses `n-card/r20/source/`. They have separate linker scripts and build directories.

```sh
make -C blocksds
make -C r20 DEVKITPRO=/path/to/r20-sdk
```

nrioTool uses the [unified C driver](r20/unified/README.md) for read-only diagnostics and writable filesystem access. The [earlier experimental read-only build](r20/experimental/README.md) is still available for comparison. Neither changes the historical matching build.

## Byte-matching build

```sh
make DEVKITPRO=/path/to/r20-sdk verify
```

This builds `build/matching/nrio.dldi` and compares it with the reference using `cmp`. Use `make C_ONLY=0` to build that variant without running the comparison. The expected SHA-256 is

```text
716937fa83dda22df3b27bf2c08ce9ea9a0209c6d64498a83b527c0dddae8978
```

Byte matching from C remains for the two ECC transfers, page operation dispatch, NAND page copying, geometry initialization, zone loading, and the two mapped sector operations.

## Compare driver behavior

After building both configurations, run the ARM926 differential checks with Python and Unicorn 2.1.4 installed.

```sh
python3 r20/scripts/check_c_behavior.py
```

The checks compare function results, driver state, buffer writes, and Slot-1 traffic with scripted NAND I/O. They cover 416 scenarios each at the original and relocated load addresses, including the public startup, read, and write entry points. The write transport checks add 32 scenarios at each address. They exercise the public sector-write entry point with simulated Slot-1 FIFO stalls, NAND-ready polling, and both erased and previously mapped blocks. They compare Slot-1 traffic and verify the requested sectors reach the FIFO and NAND program commands complete. To run these cases alone, use `python3 r20/scripts/check_c_behavior.py --write-transport-only`.

Apache Thunder tested the C build on a physical N-Card using GodMode9i. It mounted the card, deleted the benchmark's pad file, and copied a file between folders successfully. The benchmark reported about 4.2 MB/s for sequential and random 2 MiB reads. At the time, writes appeared to stall with both the C build and the stock driver. [Original hardware test notes](r20/compiled-from-c/README.md#hardware-test)

The current BlocksDS driver was benchmarked against the stock driver on the same cart with ARM9 selected and a 4096-byte C buffer. [BlocksDS benchmark results](blocksds/README.md#direct-write-hardware-results)

## Physical NAND recovery

The [raw NAND recovery toolkit](recovery/raw-nand/) uses one DS app with directly linked recovery code to access physical NAND from sector 0. See the [recovery instructions](recovery/raw-nand/#recovery-instructions) and [Apache Thunder’s hardware findings](recovery/raw-nand/#hardware-results).

## Upstream integration

For standard filesystem reads and writes, start with the [filesystem DLDI callbacks](r20/source/dldi/) and the [flash translation layer](r20/source/ftl/). These sources use the driver's existing NAND page programming and mapping path. The raw toolkit's erase-block restore code is specific to its physical NAND recovery modes. The historical build uses devkitARM r20 to reproduce the original binary. Its assembly normalization step preserves the original global offset table layout.

The reconstructed driver has no project-wide license file in this repository. The [third-party notices](recovery/raw-nand/compiled/licenses/) identify components distributed with the recovery app. Confirm the reconstructed sources' license and provenance with the project maintainers before upstream integration.

## Source tree

| Directory | Contents |
| --- | --- |
| `r20/source/dldi` | DLDI header and six public entry points |
| `r20/source/card` | Slot-1 command framing in C, plus bulk NAND data transfers and ECC generation |
| `r20/source/nand` | ECC correction, spare-area operations, and page selection |
| `r20/source/ftl` | Geometry, logical-to-physical mapping, block allocation, state, and sector I/O |
| `r20/source/system` | Original strings and position-independent global offset table |
| `r20` | Historical SDK setup and reference-matching linker layout |
| `blocksds` | Standalone modern driver source, build, and linker layout |
| [`recovery`](recovery/) | Physical NAND tools, recovery tests, and the deprecated nrioTool snapshot |
| [`research`](research/) | Boot ROM, uDisk, and USB writer reconstructions |

## Firmware and USB research

[Main ROM C reconstruction and stock XMenu launch research](research/main-rom/) covers the first-stage loader, ARM7 handoff, physical file map, and save-selector commands. It is a host-buildable model, not a replacement boot ROM.

[DSFlash2 0.3Z host and writer reconstruction](research/dsflash2/) covers the old Windows client's image preparation, Burn transfer sequence, and selected 8051 routines. It is separate from the later N-Card USB tools. The [safe-mode USB comparison](research/safe-mode-usb/) tracks the matching Windows NAND writer and explains where the save bytes and boot spare records come from.

The [uDisk notes and tools](research/udisk/) cover the stock updater, installed runtime, and filesystem formatting.

## Binary and protocol evidence

- XuluMenu's driver matches the drivers published by nrioTool and DS-Homebrew byte for byte. The XMenu 2.55 `xmenu.dat` in nrioTool's stock image contains the same 19,724-byte driver at file offset `0xD272C`. In that copy, the feature byte at `0x64` is `0x21`, advertising reads only. XuluMenu sets it to `0x23`, also advertising writes. XuluMenu identifies its driver as compatible with uDisk 1.45. The copies establish compatibility and provenance, and the final historical release date remains unverified. [XuluMenu README](https://github.com/ApacheThunder/XuluMenu/blob/7ceabcbc9331f84a8c4fcde38b6f60193405ee8a/README.md) · [nrioTool stock image](https://github.com/ApacheThunder/nrioTool/blob/66fe785c0e71366cd79647078763072fd12cfce7/nrioFiles/nrio_basicimage_1995712_16g.img) · [DS-Homebrew NRIO staging](https://github.com/DS-Homebrew/DLDI/tree/3d3ab984a718e9be9e0af7805ae3ef2277bef7a1/staging/nrio)
- The original startup, constructor support, and GCC unsigned division objects match devkitARM r20. The recovered C matches using ARMv4T code generation, ARM7TDMI scheduling, `-O2`, and `-fPIC`. This is consistent with a 2007-era devkitARM build. [devkitARM r19 release announcement and GCC lineage](https://sourceforge.net/p/devkitpro/news/2006/05/devkitarm-release-19/)
- The driver sends standard NAND opcodes in proprietary Slot-1 frames. For example, `D1 61 90` requests the NAND ID, `D1 61 00` and `D1 61 30` bracket a read, and `D1 61 60` and `D1 61 D0` bracket an erase. Transfers use the card command registers, ROMCTRL, and the Slot-1 FIFO. The setup also writes the AUXSPICNT high byte to enable the card interface and its completion IRQ. [nrioTool cartridge commands](https://github.com/ApacheThunder/nrioTool/blob/4cf70ae13f908e2391cd608f833699d711a7d92a/arm9/source/nrio_card.c)

## REA analysis

REA 6.9.0 with Ghidra 12.1.4 was used to recover control flow and cross-check the reconstructed C against the ARM instructions. The included Ghidra script marks Slot-1 I/O regions volatile so the decompiler preserves polling loops and FIFO reads.

Build the matching configuration for the original routine addresses. Run from the source directory with `rea` on `PATH` and `GHIDRA_INSTALL_DIR` set to the Ghidra installation.

```sh
mkdir -p build/ghidra
"$GHIDRA_INSTALL_DIR/support/analyzeHeadless" "$PWD/build/ghidra" nrio \
  -import "$PWD/build/matching/nrio.elf" -scriptPath "$PWD/r20/scripts/ghidra" -preScript MarkCardIo.java
REA_GHIDRA_PROJECT_PATH="$PWD/build/ghidra/nrio.gpr" \
  rea decompile-all "$PWD/build/matching/nrio.elf" --provider ghidra \
  --address-start 0xbf800080 --address-end 0xbf804bab --output "$PWD/build/rea"
```

These commands create a fresh Ghidra project. Use fresh output directories for an independent rerun. [morluto/rea](https://github.com/morluto/rea)
