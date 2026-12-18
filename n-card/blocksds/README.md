# BlocksDS NRIO DLDI

A standalone read/write DLDI for N-Card and compatible NAND flashcarts.
Plain `make` builds the **Direct Write** driver.

## Build and patch

Install BlocksDS and the Wonderful ARM toolchain. Open a terminal in this
folder and run `make`. The file to use is `build/nrio.dldi`. You can ignore
the other build outputs unless you are debugging the driver.

To patch an existing homebrew app, run the SDK's DLDI patcher on a copy of
the app.

```sh
dldipatch patch build/nrio.dldi app.nds
```

The app needs a **16 KiB DLDI slot**. Patch a fresh copy and check that the
launcher does not replace the driver. Older `dlditool` builds may warn about
an undersized slot and still write to it.

Copy this entire directory to build outside the repository. It needs no
r20 objects or nrioTool files. Override `BLOCKSDS` and
`WONDERFUL_TOOLCHAIN` if they are installed in non-default locations, or
set `ARM_NONE_EABI_PATH` to the compiler's bin directory. For full commands
use `make VERBOSE=1`. For a clean build use `make clean`.

## Layout and compatibility

| Code | Responsibility |
| --- | --- |
| `source/dldi/` | Standard callbacks, argument checks, and header |
| `source/ftl/` | Logical sectors, block mapping, and writes |
| `source/nand/` | NAND pages and ECC |
| `source/card/` | Slot-1 commands and bounded FIFO transfers |

The app sees a flat disk of 512-byte logical sectors. The flash translation
layer (FTL) uses the cart's map to find those sectors inside 2 KiB NAND
pages. Because NAND erases whole blocks, writes use a replacement block
and preserve data that the request does not overwrite. Spare bytes at the
end of each page carry block markers and error-correcting codes (ECC).

The build uses the SDK's ARM7 DLDI specs and linker script. The ARM command
and FIFO loops and the Thumb block mapping code all target ARM7TDMI. The
same driver runs on ARM7 or ARM9. Let the host assign Slot-1 to the CPU
running the callbacks. BlocksDS can select ARM7 in Auto, or an app can
call `dldiSetMode(DLDI_MODE_ARM9)` before mounting.

The driver uses ordinary sections and requires only `FIX_BSS` beyond normal
header relocation. The build measured 10,072 bytes on disk and 15,244 bytes
including BSS, leaving 1,140 bytes in a 16 KiB slot. The linker checks that
at least 512 bytes remain for the BlocksDS default FAT cache. Startup
invalidates the previous mount and rebuilds the mapping from NAND without
clearing the whole workspace.

The earlier Direct Write build completed ARM9 reads and writes on hardware.
The startup cleanup and forced-ARM7 writes have been checked in emulation.
They still need a hardware pass.

See [porting notes](PORTING.md) for host and loader integration.

## Direct Write hardware results

These results are from the earlier Direct Write build. Sequential comparison
on the same physical N-Card and pad file, with ARM9
selected and a 4096-byte C buffer. Stock uses the original driver with
relocation corrected. All figures are as displayed by the benchmark.

| Request size | Direct Write | Stock |
| --- | ---: | ---: |
| 2 MiB read | 4.217 MB/s | 4.276 MB/s |
| 512-byte write | 1.079 MB/s | 1.176 MB/s |
| 1 KiB write | 1.951 MB/s | 2.067 MB/s |
| 1 MiB write | 1.546 MB/s | 1.615 MB/s |

Direct Write is the fastest tested reconstruction in this comparison. It
uses the ARM command and FIFO routines, shifts and exact zone arithmetic
for block mapping, and passes aligned write sectors directly to the FIFO.
An unaligned sector still uses the scratch buffer. The driver does not
add a write cache or remove transfer timeouts.

To repeat the comparison, use the same [DLDI benchmark](https://github.com/asiekierka/dldi-driver-benchmark),
cart, and `benchmark_pad.bin` for both runs. Select ARM9, set **C buffer
size** to **4096**, and swap only the DLDI.

## Checked V2 sector reads

The normal filesystem read path votes across the three 24-bit spare ECC
copies per sector. A data-bit correction happens in memory and is checked
again. An isolated ECC-bit error leaves data unchanged. A missing majority
or uncorrectable syndrome fails the request and invalidates the mount.
Discard the entire failed request. Restore a clean source before remounting.
There is no scrub write. Raw NAND reads, B7 accesses and internal block
copy operations are separate paths. Earlier speed numbers predate this check.

Run `sh tests/driver-ecc.sh` from this directory. From the parent n-card
directory, with the existing format fixture built, also run
`python3 blocksds/tests/arm-ecc.py blocksds/build/nrio.elf blocksds/build/format-host.so`.
