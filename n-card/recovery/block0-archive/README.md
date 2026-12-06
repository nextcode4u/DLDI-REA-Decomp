# N-Card block-0 archive

Use your own pre-fault backup first. These are reference captures from specific
carts, not universal recovery images. Several entries share a NAND ID and
geometry but differ in boot tables or spare bytes. A matching sticker,
capacity, or NAND ID is not enough to select an image.

| Source cart and layout | NAND ID | Erase-block geometry | Verification |
| --- | --- | --- | --- |
| [8 Gbit DS Linker, patched safe mode](ds-linker-8gbit-patched-safe-mode.zip) | `2514D3EC` | 128 pages, 2,048 main + 64 spare bytes per page | Source cart booted on DS Lite and DSi after the targeted safe-mode update. Full block-0 restore and readback passed in emulation only. |
| [8 Gbit DS Linker, direct boot to hidden XuluMenu](ds-linker-8gbit-hidden-xulumenu.zip) | `2514D3EC` | 128 pages, 2,048 main + 64 spare bytes per page | ROM initialization and read-only FAT mount passed on the source cart. Backup CRCs verified. No boot or restore test recorded for this capture. |
| [16 Gbit ExpressCard, hidden XuluMenu, modified main ROM](expresscard-16gbit-hidden-xulumenu-modified-rom.zip) | `2555D5EC` | 128 pages, 2,048 main + 64 spare bytes per page | Both tables select hidden XuluMenu at `0x80000`. Read-only FAT mount and backup CRCs passed. No restore test recorded. |
| [16 Gbit ExpressCard, patched safe mode](expresscard-16gbit-patched-safe-mode.zip) | `2555D5EC` | 128 pages, 2,048 main + 64 spare bytes per page | Primary selects patched safe mode at `0x20000`, secondary selects hidden XuluMenu at `0x80000`. Read-only FAT mount and backup CRCs passed. No restore test recorded. |
| [16 Gbit DS Linker, patched safe mode and modified main ROM](ds-linker-16gbit-patched-safe-mode-modified-rom.zip) | `2555D5EC` | 128 pages, 2,048 main + 64 spare bytes per page | Primary selects patched safe mode at `0x20000`, secondary selects hidden XuluMenu at `0x80000`. Read-only FAT mount and backup CRCs passed. No restore test recorded. |
| [8 Gbit DS Fire Link, primary points to `0x20000`](ds-fire-link-8gbit-primary-20000.zip) | `2514D3EC` | 128 pages, 2,048 main + 64 spare bytes per page | Cart label inferred from the banner. Backup CRCs passed. No boot or restore test recorded. |
| [16 Gbit DS Linker, primary points to `0x80000`](ds-linker-16gbit-primary-80000.zip) | `2555D5EC` | 128 pages, 2,048 main + 64 spare bytes per page | Cart label inferred from the banner. Backup CRCs passed. No boot or restore test recorded. |
| [16 Gbit ExpressCard, before uDisk 1.45 update](expresscard-16gbit-pre-udisk-145.zip) | `2555D5EC` | 128 pages, 2,048 main + 64 spare bytes per page | Nextc0de4u’s cart. Primary points to `0x20000`. Backup CRCs passed. No restore test recorded. |
| [16 Gbit ExpressCard, after uDisk 1.45 update](expresscard-16gbit-post-udisk-145.zip) | `2555D5EC` | 128 pages, 2,048 main + 64 spare bytes per page | Same cart with original banner. Patched safe mode and uDisk 1.45 reported by Check Cart. Backup CRCs passed. No restore test recorded. |
| [16 Gbit cart with F-CARD banner, Fire Link firmware](f-card-banner-16gbit-fire-link-firmware.zip) | `2555D5EC` | 128 pages, 2,048 main + 64 spare bytes per page | Source cart boots normally per edo9300. Backup CRCs verified. No restore test recorded. |

Apache Thunder, Nextc0de4u, and edo9300 supplied the captures. PCB subrevisions are not confirmed.
No listed image is confirmed to restore boot on another cart.

## Disturbo’s N-Card, DS Linker, and DS Fire Card captures

Cart labels and capacities are as reported by Disturbo. Both banner copies
match the titles below (decorative padding omitted). All six backups pass
their recorded main and spare CRCs and have 128 pages per erase block, with
2,048 main bytes and 64 spare bytes per page. The primary table starts at
`0x20000` and the secondary table at `0x40000` points to `0x80000` on all six.
PCB revisions, stock firmware status, and restore results are not confirmed.

| Reported cart | Banner | Recorded NAND ID |
| --- | --- | --- |
| [1 GB N-Card](n-card-8gbit-disturbo.zip) | N CARD | `2514D3EC` |
| [2 GB N-Card](n-card-16gbit-disturbo.zip) | DS FIRELINE | `A555D5EC` |
| [8 Gbit DS Linker](ds-linker-8gbit-disturbo.zip) | DS LINKER | `2514D3EC` |
| [16 Gbit DS Linker](ds-linker-16gbit-disturbo.zip) | DS LINKER | `2555D5EC` |
| [8 Gbit DS Fire Card](ds-fire-card-8gbit-disturbo.zip) | F-CARD | `2514D3EC` |
| [16 Gbit DS Fire Card](ds-fire-card-16gbit-disturbo.zip) | F-CARD | `2555D5EC` |

The two DS Fire Card captures and edo9300’s F-CARD capture have identical
`main.bin` and `spare.bin` files, but their original `backup.info` files differ.
The two Disturbo files differ in the recorded NAND ID. Their recorded
`0x40000` anchor sector differs from edo9300’s. The archive keeps each
capture with its own metadata. Identical block-0 bytes do not establish
identical hardware or make the backup manifests interchangeable.

## Janni9009’s N-Card, DS Linker, and original NeoFlash MK5 captures

Janni9009 identified the carts below and reported that they were stock apart
from updates to the final uDisk and XMenu versions for each cart. The exact
firmware versions and PCB subrevisions have not been independently verified.

| Reported cart | Banner | Recorded NAND ID |
| --- | --- | --- |
| [1 GB N-Card, FireLine banner](n-card-8gbit-fireline-banner-janni9009.zip) | DS FIRELINE | `A514D3EC` |
| [1 GB N-Card, N-Card banner](n-card-8gbit-n-card-banner-janni9009.zip) | N CARD | `2514D3EC` |
| [16 Gbit DS Linker](ds-linker-16gbit-janni9009.zip) | DS LINKER | `2555D5EC` |
| [16 Gbit NeoFlash MK5 (original)](neoflash-mk5-16gbit-janni9009.zip) | MK5 GIGA SYSTEM | `2555D5EC` |

All four main and spare images pass their recorded CRCs. Each erase block
has 128 pages with 2,048 main bytes and 64 spare bytes per page. The primary
table at `0x8000` starts at `0x20000`, and the captured secondary table at
`0x40000` starts at `0x80000` on all four. No restore test is recorded.

The main and spare images from Janni9009’s 16 Gbit DS Linker match
Disturbo’s 8 Gbit DS Linker byte for byte. Their manifests record different
NAND IDs, so both are retained with their own metadata.

## What the downloads contain

Each download has 256 KiB of main data and 8 KiB of spare data. The 8 Gbit
patched safe-mode reference includes a hash manifest and one anchor sector at
`0x40000`. It has no `backup.info` because the capture ends before the anchor
sector at `0x80000`. The other downloads retain their original `backup.info`,
including both recorded anchor sectors.

The three November 27 entries from `Dumps.zip` came from
`ExpressCard1_ModifiedRom`, `ExpressCard2`, and `DSLinker_ModifiedRom`,
respectively. The banner-identified Fire Link and 16 Gbit DS Linker entries
came from `block0-000` and `block0-001` in Apache's November 26
`BootlegDumps.zip`. The before/after ExpressCard captures came from Nextc0de4u’s SD backups
`block0-000` and `block0-002`. The pre-update `block0-001` is identical to
`block0-000` and is not duplicated here. The two published backups have
different anchor sectors, so the pre-update backup may fail the normal restore
check on the post-update layout.

edo9300 supplied the 16 Gbit capture from an unlabeled cart that shows an
F-CARD banner. Check Cart matched the Fire Link 8G rev 1 boot map and safe-mode
ARM9, but that firmware match does not identify the PCB or NAND capacity.
The NAND probe reported 4,194,304 sectors (2 GiB), and the secondary table
matched the uDisk 1.45 layout. Both banner copies say F-CARD.

No full ROM dumps are included. Restoring block 0 does
not restore the later firmware or filesystem. [Download checksums](SHA256SUMS)

## Banner-stripped bootleg captures

The other six captures in `BootlegDumps.zip` each have 64 pages per erase block
(128 KiB main and 4 KiB spare). Their primary tables at `0x8000` all start at
`0x40000`. Main and spare CRCs pass for all six. They are available for layout research as a [banner-stripped ZIP](bootleg-block0-banner-stripped.zip).
It contains six main images and one shared, unchanged spare image. Both
banner slots are filled with `FF` and the original backup manifests are
omitted. These are **not ready-to-flash recovery images**.

| Capture | Banner title | NAND ID |
| --- | --- | --- |
| `block0-002` | Professor Layton and the Curious Village | `1580F1EC` |
| `block0-003` | Brain Age | `1D80F1AD` |
| `block0-004` | 42 All-Time Classics | `1580DAAD` |
| `block0-005` | Animal Crossing: Wild World | `1D80F1AD` |
| `block0-006` | Professor Layton and the Curious Village | `1580F1EC` |
| `block0-007` | Dora the Explorer: Saves the Snow Princess | `9510DAEC` |

### What the bootleg captures tell us

The six 64-page captures contain five distinct banner pairs, but all six
have the same 4 KiB spare image and the same primary map. The spare image
has three matching known ARM7 copies at pages 1, 4, and 5. Spare page 0
is all `FF` in these samples, which does not make it disposable on other
carts. The captured targets at `0x40000` have wrapped firmware headers.
The game banners are not evidence that those captures still boot the
original game.

The separate pre-modification NSMB raw-main prefix has a valid DS game
header at `0x40000`. All 1,489 map entries required by its declared ROM
size are in range on 128 MiB NAND. That prefix does not include the full
game or any spare bytes. The shared table has 16,384 entries, and its
unused tail reaches beyond both 128 MiB and 256 MiB NAND. Validate the
used map rather than treating the entire table as a verified mapping.

These findings support a metadata-only index and a targeted repair when
original bytes survive. They do not establish a donorless restore for
an erased block 0. No game banners or game ROMs are included in the ZIP.

## Hardware recovery result

Apache confirmed a DSi SD cold recovery on NAND ID `2555D5EC` using the
original spare data from that same cart. It booted afterward. The dump supplied
with that test was captured before the successful restore and is not an
additional known-good image. This result verifies the recovery route on that
cart, not any of the archive downloads.

## Before choosing an image

Save a copy of whatever is still readable, including the spare area and Check
Cart report. Use the surviving boot tables and anchor sectors to compare the
target with the reference. If you can't establish a match, keep the capture for
diagnosis. The normal restore checks the backup and live anchors. Force Restore
does not check the source layout. A successful readback proves the bytes were
written, not that they will boot.

[Recover a cart that won’t boot with nrioTool](https://github.com/ApacheThunder/nrioTool/blob/main/docs/recover-a-bricked-cart.md)
