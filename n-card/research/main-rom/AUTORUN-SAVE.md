# uDisk autorun and XMenu save modes

Apache Thunder’s hardware notes pointed to three stock autorun filenames and a separate 4 Mbit save option in XMenu. These are two different launch paths.

## Stock uDisk 1.45

ARM9 routine `0x020008E4` looks for the following files in the root of the cart filesystem. The first present file wins. With none present, this path does not issue a save pair or launch a file.

| Priority | File | C1 command words | Matching XMenu save setting |
| --- | --- | --- | --- |
| 1 | `autorun1.nds` | `0B600000` / `0C000000` | EEPROM 4 Kbit |
| 2 | `autorun2.nds` | `0B6B0000` / `0C200000` | EEPROM 64/512 Kbit |
| 3 | `autorun3.nds` | `0B740000` / `0C330000` | FLASH 2 Mbit |
| 4 | `xmenu.dat` | `0B6B0000` / `0C200000` | Same initial pair as slot 2 |

The stock launch routine has no fourth autorun slot for 4 Mbit saves. This is only the initial configuration for `xmenu.dat`. XMenu can change it when it launches a game. The pairs correspond to bytes `60 00`, `6B 20`, and `74 33` observed in direct-boot NAND headers. That correspondence alone does not show when the ASIC consumes those header bytes.

## Stock XMenu 4 Mbit

In the tested XMenu, choosing the 4 Mbit setting reserves `0x80000` save bytes and calls the ARM7 patch helper at `0x02007730`. The first save command pair is still `74 33`, as for FLASH 2 Mbit. The helper opens the game ROM read-only and checks its header, including the ARM7 entry and load addresses. A successful patch uses a separate file at `/DSYSTEM/SYSTEM.SDB` with a `0x4000`-byte header chunk and a `0x3C000`-byte ARM7 window. The launch path can map that overlay in place of the original ranges. It does not rewrite the original NDS through this path.

The replay uses a synthetic ARM7 window and observes the stock code relocate one literal in the window written to the overlay. Game-specific patch finders and device I/O are mocked. This establishes that it patches ARM7 content, but not which games work or how much SRAM any cart has.

## Reproduce

With Python Unicorn 2.x, run from this folder.

```sh
python3 tests/trace_autorun_save.py /path/to/udisk.nds /path/to/xmenu.dat
```

The test checks all 16 file-presence combinations, runs the XMenu save selector with both patch outcomes, and verifies the overlay writes. It accepts the archived installed `udisk.nds` or the `nand_stable_25/udisk.nds` from the stock update package. Use `xmenu.dat` from nrioTool’s `assets/starter.zip` for the XMenu replay. The file from the stock update ZIP is a different binary and is not verified by this XMenu trace. The test pins the inputs by SHA-256. No firmware binaries are included.
