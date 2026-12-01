# N-Card main ROM C reconstruction

This is the source and research handoff for Apache Thunder. It covers the
first-stage ROM's cartridge setup, next-ROM loader, and ARM7 rendezvous.
It also reconstructs the pieces we verified in stock XMenu that make a
custom menu plausible. This is a host-buildable behavioral decompilation,
not a byte-matching ARM header/ROM build or a replacement that can be
flashed. It contains no ROM images, NAND dumps, or embedded key data.

## What’s in the source

- `source/bootstrap.c` models the initial CPU setup and relocation as callbacks.
- `source/arm9.c` reconstructs `0x020005EC`, the `0x66` and `C1` cartridge helpers, the `B7` transfer loop and next-header load. The three C1 parameters are `0x0D210000`, `0x0FB00000`, and the word at current header offset `+8`. After copying the next header to `0x027FFE00`, ARM9 reads its ARM9 and ARM7 ranges using that header, then signals the handoff.
- `source/arm7.c` reconstructs the wait/jump decision. The stock 64-byte stub clears IME and IE, waits on `0x027FFE60`, then loads its next entry address from `0x027FFE34`. The later captures use the `0x1918027E` handoff. An earlier DS Linker spare record uses `0x1118027E`. Its corresponding alternate ARM9 transfer literal is supported in the model based on the separate encrypted-window replay, not a fourth complete logical ROM dump in this test.
- `source/xmenu.c` models the bounded, read-only FAT-to-FTL map calculation, C1 map selection words, the first save-selector command pair, and lookup of an eight-byte `SAVETYPE.SDB` record.
- [Boot code map](BOOT-CODE.md) records the original addresses, the CPU startup outside the host model, and what is still opaque.

## What Apache’s dumps now establish

| Logical ROM | What it matches on all three carts |
| --- | --- |
| `0x0000–0x03FF` | Raw main NAND `0x0400–0x07FF` |
| `0x0400–0x07FF` | Eight copies of the first 64-byte spare record at `0x80` intervals |
| `0x0800–0x0BFF` | Eight copies with the first 32 bytes set to `FF` and the last 32 from that same spare record |
| `0x0C00–0x0FFF` | Raw main NAND `0x0000–0x03FF`, exactly 1,024 bytes |
| ARM7 at `0x8800` | 64 bytes matching each of spare pages 1, 4 and 5 |

The prefix at `0x0C00` starts with `gao`. Only the first 20 bytes are
potentially nonzero in these samples. The legacy NAND host DLL writes
the save pair at raw offsets `0x0E–0x0F`. Those pairs match the save
command parameters observed in stock XMenu, but the first-stage code does
not show who reads the pair on direct boot.
[Host writer replay](../safe-mode-usb/README.md)

The mapping describes the header read in these captures. The
first stage switches ASIC modes and then uses `B7` to read the **next**
ROM. That does not show that a `B7` read in the original main-ROM mode
exposes the same early windows. nrioTool can now log both read paths.
The stock header setup word `0x10830000` appears on both 64- and
128-page dumps in the sample set, so it cannot identify erase geometry
by itself.

### Block-0 spare and prefix cross-check

Apache's `Dumps.zip` and `BootlegDumps.zip` contain 11 captures, not
necessarily 11 distinct carts. All 11 main headers say `DSGB`, and the
three ARM7 spare copies match within each capture. All eight captures in
the bootleg archive have an all-`FF` spare record at `0x00–0x3F`. All
three in the logical ROM archive have a populated record there, mirrored
in the logical header view as shown above. Neither observation identifies
that record as ECC or proves it can be discarded. Preserve it when it is
available. The boot-key fragment in spare records 2 and 3 overlaps
between records, so it is not two or three complete copies of the fragment.

Cross-checking the NAND IDs in the backup metadata, raw byte `0x13` is
`4F` on the 128 MiB samples and `CF` on the 256 MiB, 1 GiB and 2 GiB samples.
Both values occur on 64-page erase blocks, and `CF` also occurs on
128-page blocks. So this byte alone identifies neither the capacity nor
the erase size. The stock host writer hardcodes `CF`. Whether a boot
path uses the byte as a configuration flag or for something else is
still unknown. The card's ROM chip-ID reply and its physical NAND ID
are separate observations. Do not derive either from this byte.

The modified DS Linker’s decoded secure area differs from the stock
ExpressCard only at `0x4008–0x400F`. Both ExpressCards match each other
there. The stored/decoded CRCs are `3682/BF15` and `450D/9F6A`
respectively. Apache’s custom key and game-code combination failed on
hardware. Apache also reported that his corrected-CRC main-ROM edit
still did not appear on the 3DS HOME Menu. That makes the CRC alone an
insufficient explanation for that case. Neither the dumps nor this
reconstruction establish which 3DS check rejected it.

## What this gives a custom XMenu

Apache’s physical-address hypothesis is confirmed for the stock XMenu
image from nrioTool’s starter bundle. The launch map walks the file’s FAT
chain in `0x4000`-byte chunks, then calls the NRIO FTL translator to turn
logical addresses into physical NAND byte addresses. It does not hand
the ASIC volume-relative sector numbers. The main ROM instead starts
from a pre-existing ASIC route and never performs this FAT walk.

We observed selection of a NAND-backed launch map and distinct C1 pairs
selected by the save mode. Stock XMenu also prepares a `.SAV` path and
can make additional command calls after that setup. We have not
reconstructed the entire save lifecycle or every ROM/save map variant.
The database’s numeric values are not claimed as physical save sizes.
[Autorun save slots and XMenu’s 4 Mbit patch](AUTORUN-SAVE.md) documents
the three stock uDisk slots and the XMenu ARM7 overlay confirmed in replay.
No save configuration instruction was identified in the first-stage
cartridge load sequence. The host writer identifies how the raw prefix
is constructed, not whether the ASIC consumes it on direct boot. The best
next evidence would be a read-only bus trace from an untouched direct-boot
cart and one stock XMenu game launch, with the game’s save type known
independently.

Apache’s modern XuluMenu bootloader hands control to an existing stock
XMenu using a compatibility flag. It’s useful corroboration, but the
stock retail-game map and save logic traced here are in the stock
binary, not the open-source loader. [XuluMenu bootloader source](https://github.com/ApacheThunder/XuluMenu/blob/7ceabcbc9331f84a8c4fcde38b6f60193405ee8a/bootloader/source/boot.c)

## Test it

```sh
make test
python3 tests/inspect_capture.py cart-rom.nds main.bin spare.bin
# The replay tests also need Python Unicorn 2.x and your own input files.
python3 tests/trace_original.py cart-rom.nds
python3 tests/trace_xmenu.py xmenu.dat
python3 tests/trace_autorun_save.py udisk.nds xmenu.dat
```

The original ARM9 replay matched all nine transfers for a synthetic next
ROM behind each of Apache’s three original first-stage binaries. The
two loaded binaries and ARM7 handoff matched too. Isolated stock XMenu
replays matched a fragmented FAT chain, three map addresses, and all six
tested save-selector inputs. The mocked I/O does not reproduce electrical
timing, NAND programming, or full-console boot. No write path from this
model was integrated into nrioTool.

The stock XMenu image studied has SHA-256
`e6570e7fe26bebb924993853980c5061cdab4b6cc9eb66027324631e53c270a1`.

## Credits

Apache Thunder supplied the captures, layout and custom-XMenu leads,
and hardware testing. This reconstruction was developed with AI
assistance and checked against the dumps and original code in emulation.
