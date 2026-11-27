# DSFlash2 menu image, USB identity, and spare replay

## The new Windows packages

- `dsgb.zip` contains a different `dsflash2.exe` from the NOR 0.3Z executable. Its SHA-256 is `2b6a2f511dd68824a9d44b47978f49882588c826120aef8d3894b79a7c264d66`. The application code sections aren't present as plain sections on disk. The export names for the save-type and Burn modules survive in the wrapper, but the host Burn routine and its exact USB detection filter are not yet recovered.
- `SaveType.ini` is a game-code database with separately named `savetype` and `title` fields. It agrees with both game entries for which this image has an INI row. The third game has selector zero and no entry in this copy of the INI. That's consistent with a missing-entry default, but doesn't establish that this exact INI generated the file.
- `DSGBAFLASH.zip` contains `dsgbafls.exe`. Its config enables an LPT option, and the bundled `dsgbaflssetup.exe` identifies itself as DSGBA FLASH 1.6 and includes WinIo drivers. Both packages have the same `EnumDll.dll`, which exposes SCSI/drive enumeration. That doesn't establish that the two executables support the same hardware or that this one only works with Slot-2.

## What dbg.bin is

The split archive was joined, raw-DEFLATE decoded, and checked against its ZIP length and CRC32 `69BEDD6E`. It holds a 70,123,520-byte logical image with a `DSGBA PASS` header at offset zero. The original ARM9 decompressor wrapper at `0x02001228` expands the inner program to `0x02320000`. The reproducible expansion identifies itself as **DSGBA GAME MENU v1.0** and displays an L+R sync-save action. It isn't uDisk or XMenu.

The expanded menu reads a four-word control area at logical `0x1EFF0` before reading its 36-byte game records from `0x1F000`. The record count is the word at `0x1EFFC`. The three extents in this image are adjacent and start on 128 KiB boundaries:

| Game code | Image start | Extent | Save selector | SaveType.ini |
| --- | --- | --- | --- | --- |
| AMCE | `0x20000` | `0x1880000` | 3 | 3 |
| A2DE | `0x18A0000` | `0x13C0000` | 2 | 2 |
| A8TE | `0x2C60000` | `0x1640000` | 0 | absent |

The record's fourth word, at `+0x0C`, is used in save handling at ARM9 `0x02322494`. It is `0x42A0000` for the first entry and game start plus `0x2000` for the other two. The type-3 launch branch issues a `7A` command and the other branch issues `7B`. Both then issue `7C` with the record's first word, the game-image offset. These are different commands from the stock XMenu save selectors. This confirms the menu uses the record and that the 70 MB file is a menu-plus-games image. It doesn't identify where the Windows writer places the image in physical NAND or prove a NinjaPass uses this layout.

## Device identity

| Reference firmware | USB VID:PID | USB product string | Bulk endpoints |
| --- | --- | --- | --- |
| 0.3Z embedded 8051 NOR writer | `6666:5678` | `DSGBAFLASH` | `81` IN, `01` OUT |
| Later Windows DLL's embedded NAND4/NAND5 writer | `6666:5678` | `DSGBAFLASH` | `81` IN, `01` OUT |
| ExpressCard and 8 Gbit Fire Link safe mode | `6666:5679` | `USB NDS Fireline` | `82` IN, `02` OUT |
| Archived N-Card safe mode | `6666:5679` | safe-mode descriptor family | `82` IN, `02` OUT |

The ExpressCard descriptor is at ARM9 offset `0x135E8`. The 8051 NAND writer descriptor is at offset `0xC9B` in both embedded images. This supports Apache's recollection of different identities. Because the two physical dongle payloads use the same identity despite different command sets, VID/PID alone also cannot prove the correct writer is running. It does not yet tell us which filter the packed Windows client uses or explain each unknown-NAND-ID report.

## Block 0 and nrioTool

The test links nrioTool's existing ARM9 `nand.o` (source revision `0dd90e4`) and runs its original Thumb instructions with a modeled Slot-1 bus. It compares the 16 `D1 44` data words with the stock ExpressCard and Fire Link 64-byte spare streams. All 64 bytes match in order with three test records at each of four page addresses, including page 0. The main data also matches its inputs. An injected program-status failure returns a failure. This checks nrioTool's transmitted spare record, not actual NAND acceptance, ECC behavior, or readback. Stock safe mode still won't write at zero.

The reports describe two distinct failures. If the console doesn't see a cart, damaged early spare boot records are a candidate. If it sees the cart but the next ROM doesn't load, inspect the primary map and its payload. The stock-layout ExpressCard2 and modified DS Linker captures share the eight initial `0x20000–0x3C000` pointers at `0x8000`, but their following groups differ:

| Capture | `0x8020` | `0x8040` | `0x8060` |
| --- | --- | --- | --- |
| ExpressCard2 | `00200053` | `00410043` | `00440052` |
| Modified DS Linker | `0045004B` | `00000052` | `00000000` |

Both samples have all `FF` bytes across `0x7000–0x7FFF`. The already redirected ExpressCard1 is a separate case and starts its map at `0x80000`. The differing groups are evidence that the data after the first eight entries isn't equivalent. These aren't paired captures from the old updater failure, so they don't explain why it appeared to work on the ExpressCard. Don't treat the continuation as padding to overwrite.

## Reproduce

Use Unicorn 2.1.4 for the two instruction replays. The image inspector runs without Unicorn when `--check-menu-code` is omitted.

```sh
python inspect_apache.py '/path/to/from apache' --check-menu-code --dumps /path/to/Dumps.zip
arm-none-eabi-gcc -mthumb -march=armv5te -nostdlib \
  -Wl,-Ttext=0x02000000,-e,nand_program_page /path/to/arm9/build/nand.o -lgcc -o nand.elf
arm-none-eabi-objcopy -O binary -j .text nand.elf nand.bin
arm-none-eabi-nm nand.elf | rg nand_program_page
python compare_nriotool.py /path/to/nrio_stage2.nds nand.bin 0x02000310
```

Use the symbol address from your own link in place of `0x02000310` if it differs. No original binaries, commercial ROM data, or hardware dumps are included.
