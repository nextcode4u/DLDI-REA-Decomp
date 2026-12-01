# BlocksDS NRIO DLDI

A standalone read/write DLDI for N-Card and compatible NAND flashcarts.
The default build is the hardware-tested **Direct Write** driver.

## Build and patch

Install BlocksDS and the Wonderful ARM toolchain, then run from this directory:

```sh
make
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

The build uses the SDK's ARM7 DLDI specs and linker script. The ARM command
and FIFO loops and the Thumb block mapping code all target ARM7TDMI. The
same driver runs on ARM7 or ARM9. Let the host assign Slot-1 to the CPU
running the callbacks. BlocksDS can select ARM7 in Auto, or an app can
call `dldiSetMode(DLDI_MODE_ARM9)` before mounting.

The driver uses ordinary sections and requires only `FIX_BSS` beyond normal
header relocation. The reference build is 10,480 bytes on disk and takes
15,652 bytes including BSS. That leaves 732 bytes in a 16 KiB slot, enough
for the BlocksDS default FAT cache's 512-byte sector. Startup clears only
the driver's workspace. The linker checks the reservation on every build.

## Tests

```sh
make test
```

Tests need the full checkout, a host C compiler, Python with Unicorn,
`readelf`, and mtools. You can override `HOST_CC`, `PYTHON`, and `READELF`.
The suite checks relocation and stack use, both erase-block geometries,
file copy/delete and remount, zone arithmetic, ECC, and short or stalled
transfers. Modern and older homebrew have run with earlier builds of the
portable 16 KiB driver. Direct Write completed ARM9 reads and writes on
hardware. Its forced-ARM7 writes are verified in emulation, not on a cart.

The diagnostic `make TRACE=1` and private Pico `RETAIL_PREVIEW=1` and
`RETAIL_SAVE=1` builds stay separate from the public driver.

See [benchmark results](bench/README.md#direct-write-hardware-results)
and [porting notes](PORTING.md) for host and loader integration.
