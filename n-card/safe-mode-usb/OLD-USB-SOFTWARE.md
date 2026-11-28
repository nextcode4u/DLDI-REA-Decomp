# FireLine installer and the NinjaPass menu

## What the dumps establish

`nrio_data (1).bin` and `nrio_data.bin` have the same SHA-256
`4603f9ace3b9d81d0a64e7453c749aa86d6279225c10b5ac00e46e14619e2e05`
and compare byte for byte. This is still the single-game NSMB NAND
capture with a primary table at `0x8000` and NEW MARIO at `0x40000`.

The supplied NinjaPass Junior ROM and the generated DSGBA `dbg.bin`
have the same first 512 bytes and the same outer ARM9 decompressor.
Executing that decompressor offline for both yielded two `0x198E0`-byte
ARM9 payloads. They differ at exactly eight bytes, all in the two
menu title strings (`DSGB` versus `NINJ`). The NinjaPass image has one
game in its logical directory at `0x1F000`, and its first game header at
logical `0x20000` is Yoshi's Island (AYIE).

The shared menu reads the directory through the ordinary `B7` ROM
reader at ARM9 `0x02320478`. That is a logical address within the
mapped ROM, not a raw NAND address. The selected game offset is passed
to command `7C` at `0x02322228`. The shared save routines transfer
AUXSPI save contents to NAND and can restore them from NAND. Examples
are the 8 KiB paths at `0x02321760` and `0x023217E0`, and the 256 KiB
paths at `0x0232181C` and `0x023218B4`. This supports Apache's Sync
Save interpretation. The screenshot's hang does not by itself tell
us which hardware operation the emulator is waiting on.

Neither logical image shows whether the factory multi-game menu
started at physical `0x40000`, `0x50000`, or `0x60000`. Their shared
code is strong evidence of common menu firmware, not identification
of the cartridge PCB or NAND geometry.

## Installer geometry

Source is Apache Thunder's `Old USB Software.rar` with SHA-256
`31c8ee80368b221f60f561f20a15a081604d84f592029fb5b6b35c4bb2ccc7ac`.
All five subfolders contain the same original `safe.exe` and the same
`safe.bin`. The 16 Gbit test folder also has `safe_edit.exe`.

The original `safe.exe` uses the flash ID formatted as eight uppercase
hex digits to look up a section in `sys.ini`. Its effects are:

| Key | Observed use |
| --- | --- |
| `CP` | Converts to bytes via `CP << 27`, or 128 MiB per unit. The traced `safe.exe` has no later read of that local. The root `Nds.exe` uses the computed capacity minus erase-block size in an address check. |
| `AD` | Converts to a flag, zero when `AD == 4` and one otherwise. `safe.exe` puts it in the input image at `0x1FFFC`. This is consistent with a four- versus five-address-cycle selector. |
| `BS` | Selects the erase cadence. `7` gives `0x20000` bytes, any other value gives `0x40000`. Program chunks are `0x20000` in both cases. |
| `CE` | The supplied files use this spelling. The traced programs look up `CS` instead. No consumer of the parsed `CS` local was found in `safe.exe`. |

Useful code anchors are `safe.exe` `0x402460–0x4027F2` (lookup and
conversion), `0x402A18` (address flag), and `0x402F7B` (erase cadence).
In the root GUI, see `0x4035D9–0x40363A` and `0x405ADF`.

Apache's custom `2555D5EC` entry specifies `CP=1, AD=4, BS=7`. Those
describe 128 MiB, the four-cycle flag and 128 KiB erases, not the
observed 16 Gbit ExpressCard geometry (2 GiB and 128 × 2 KiB pages per
erase block). The geometry implies values `16/5/8` for those three
fields if this installer uses that geometry. This is not a verified
flashing profile. The test directory still ships the same `safe.bin`
and an 8 Gbit BIOS image.

The edited executable differs at one byte, the immediate at file
offset `0x24A4` within the comparison at VA `0x40249E`. The stock
executable rejects an ID that returns index zero from its lookup.
The edit rejects index nine instead. It changes the missing-entry
check, not the address encoder, safe-mode ROM, or NAND geometry.

## This installer is not the v25 uDisk updater

Unlike the v25 updater, `safe.exe` calls the banner/boot data export.
It requests erase at NAND zero then calls `_nand_writelogob` at
`0x402F47`, before writing safe-mode payload starting at `0x20000`
and the primary index at `0x8000`. This is a host-side trace only.
It does not prove a stock safe-mode endpoint accepts those writes or
explain the reported 256 MiB wrap in a modified updater.

No device was accessed and no installer profile was modified.
