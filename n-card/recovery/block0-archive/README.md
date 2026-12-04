# N-Card block-0 archive

Use your own pre-fault backup first. These are reference captures from specific
carts, not universal recovery images. Both entries below have the same NAND ID
and geometry but different boot tables and spare bytes. A matching sticker,
capacity, or NAND ID is not enough to select an image.

| Source cart and layout | NAND ID | Erase-block geometry | Verification |
| --- | --- | --- | --- |
| [8 Gbit DS Linker, patched safe mode](ds-linker-8gbit-patched-safe-mode.zip) | `2514D3EC` | 128 pages, 2,048 main + 64 spare bytes per page | Source cart booted on DS Lite and DSi after the targeted safe-mode update. Full block-0 restore and readback passed in emulation only. |
| [8 Gbit DS Linker, direct boot to hidden XuluMenu](ds-linker-8gbit-hidden-xulumenu.zip) | `2514D3EC` | 128 pages, 2,048 main + 64 spare bytes per page | ROM initialization and read-only FAT mount passed on the source cart. Backup CRCs verified. No boot or restore test recorded for this capture. |

Apache Thunder supplied the source captures. The PCB subrevision was not
recorded for either cart. Neither exact image is confirmed to restore boot on
another cart.

## What the downloads contain

- **Patched safe mode.** The primary table at `0x8000` selects safe mode at
  `0x20000`. The ZIP includes a manifest with SHA-256 hashes and a sector
  sample at `0x40000`. It has no `backup.info` because the capture did not
  include the second anchor sector at `0x80000`.
- **Hidden XuluMenu.** The primary table at `0x8000` and secondary table at
  `0x40000` both point to hidden XuluMenu at `0x80000`. The ZIP preserves the
  original `block0-000` folder from the November 27 recovery bundle, including
  its `backup.info` and both recorded anchor sectors.

Both downloads contain exactly 256 KiB of main data and 8 KiB of spare data.
Neither includes the later firmware or filesystem. Restoring block 0 cannot
recreate data in those regions.

## Before choosing an image

Save a copy of whatever is still readable, including the spare area and Check
Cart report. Use the surviving boot tables and anchor sectors to compare the
target with the reference. If you can't establish a match, keep the capture for
diagnosis. The normal restore checks the backup and live anchors. Force Restore
does not check the source layout. A successful readback proves the bytes were
written, not that they will boot.

[Recover a cart that won’t boot with nrioTool](https://github.com/ApacheThunder/nrioTool/blob/main/docs/recover-a-bricked-cart.md)
