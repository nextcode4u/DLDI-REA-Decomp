# N-Card block-0 archive

Use your own pre-fault backup first. These are reference captures, not universal
recovery images. No download here has been verified to restore a different cart.
Compare surviving boot tables and anchor sectors before choosing an image.
A matching cart name, capacity, or NAND ID is not enough.

## Cart backups

Capacity is the reported or probed NAND size, not the download size.
1 GiB corresponds to 8 Gbit, and 2 GiB to 16 Gbit. PCB revisions are unconfirmed.

| Cart / download | NAND capacity | NAND ID | Contributor |
| --- | --- | --- | --- |
| [DS Linker, patched safe mode](ds-linker-8gbit-patched-safe-mode.zip) | 1 GiB | `2514D3EC` | Apache Thunder |
| [DS Linker, direct boot to hidden XuluMenu](ds-linker-8gbit-hidden-xulumenu.zip) | 1 GiB | `2514D3EC` | Apache Thunder |
| [ExpressCard, hidden XuluMenu and modified main ROM](expresscard-16gbit-hidden-xulumenu-modified-rom.zip) | 2 GiB | `2555D5EC` | Apache Thunder |
| [ExpressCard, patched safe mode](expresscard-16gbit-patched-safe-mode.zip) | 2 GiB | `2555D5EC` | Apache Thunder |
| [DS Linker, patched safe mode and modified main ROM](ds-linker-16gbit-patched-safe-mode-modified-rom.zip) | 2 GiB | `2555D5EC` | Apache Thunder |
| [DS Fire Link (banner ID), primary points to `0x20000`](ds-fire-link-8gbit-primary-20000.zip) | 1 GiB | `2514D3EC` | Apache Thunder |
| [DS Linker (banner ID), primary points to `0x80000`](ds-linker-16gbit-primary-80000.zip) | 2 GiB | `2555D5EC` | Apache Thunder |
| [ExpressCard, before uDisk 1.45](expresscard-16gbit-pre-udisk-145.zip) | 2 GiB | `2555D5EC` | Nextc0de4u |
| [ExpressCard, after uDisk 1.45](expresscard-16gbit-post-udisk-145.zip) | 2 GiB | `2555D5EC` | Nextc0de4u |
| [Unlabeled cart, F-CARD banner and Fire Link firmware](f-card-banner-16gbit-fire-link-firmware.zip) | 2 GiB | `2555D5EC` | edo9300 |
| [N-Card, N CARD banner](n-card-8gbit-disturbo.zip) | 1 GiB | `2514D3EC` | Disturbo |
| [N-Card, DS FIRELINE banner](n-card-16gbit-disturbo.zip) | 2 GiB | `A555D5EC` | Disturbo |
| [DS Linker](ds-linker-8gbit-disturbo.zip) | 1 GiB | `2514D3EC` | Disturbo |
| [DS Linker](ds-linker-16gbit-disturbo.zip) | 2 GiB | `2555D5EC` | Disturbo |
| [DS Fire Card, F-CARD banner](ds-fire-card-8gbit-disturbo.zip) | 1 GiB | `2514D3EC` | Disturbo |
| [DS Fire Card, F-CARD banner](ds-fire-card-16gbit-disturbo.zip) | 2 GiB | `2555D5EC` | Disturbo |
| [N-Card, DS FIRELINE banner](n-card-8gbit-fireline-banner-janni9009.zip) | 1 GiB | `A514D3EC` | Janni9009 |
| [N-Card, N CARD banner](n-card-8gbit-n-card-banner-janni9009.zip) | 1 GiB | `2514D3EC` | Janni9009 |
| [DS Linker](ds-linker-16gbit-janni9009.zip) | 2 GiB | `2555D5EC` | Janni9009 |
| [NeoFlash MK5 (original)](neoflash-mk5-16gbit-janni9009.zip) | 2 GiB | `2555D5EC` | Janni9009 |
| [NeoFlash MK5 DX](neoflash-mk5-dx-16gbit-sylverrez.zip) | 2 GiB | `2555D5EC` | SylverReZ |

Each backup contains 256 KiB main and 8 KiB spare (128 pages, 2 KiB main +
64 bytes spare per page). The patched 8 Gbit DS Linker reference has hashes and
one anchor instead of `backup.info`. The other captures retain their original
manifests. [SHA-256 checksums](SHA256SUMS)

- Disturbo’s and Janni9009’s captures pass their recorded CRCs. All ten map
  `0x8000` to `0x20000` and `0x40000` to `0x80000`. Janni9009 reports stock
  carts apart from uDisk and XMenu updates.
- Some Fire Card and DS Linker captures have identical block-0 bytes but
  different NAND IDs or anchors. Keep each capture with its own manifest.
  The ExpressCard before/after uDisk 1.45 backups also have different anchors.
- SylverReZ’s reported MK5 DX shows the `NEO MK5 GIGA Cart` banner. Both
  backup CRCs and recorded anchor CRCs match. Check Cart identified stock
  safe mode at `0x20000` and a uDisk 1.45 layout at `0x80000`. FAT mounted
  read-only, but `xmenu.dat` and `DSYSTEM` were missing at capture time.
  This is a reference backup, not a tested restore.

## Banner-stripped bootleg captures

The [research ZIP](bootleg-block0-banner-stripped.zip) contains seven 128 KiB main
images and one shared 4 KiB spare image. Both banner copies were stripped, and
the original manifests were omitted. Titles identify the original captures.
**These are not ready-to-flash images.**

| Capture | Original banner title | NAND capacity | NAND ID |
| --- | --- | --- | --- |
| `block0-002` | Professor Layton and the Curious Village | 128 MiB (inferred) | `1580F1EC` |
| `block0-003` | Brain Age | 128 MiB (reported) | `1D80F1AD` |
| `block0-004` | 42 All-Time Classics | 256 MiB (reported) | `1580DAAD` |
| `block0-005` | Animal Crossing: Wild World | 128 MiB (inferred) | `1D80F1AD` |
| `block0-006` | Professor Layton and the Curious Village | 128 MiB (inferred) | `1580F1EC` |
| `block0-007` | Dora the Explorer: Saves the Snow Princess | 256 MiB (inferred) | `9510DAEC` |
| `mario-kart-ds` | Mario Kart DS | 256 MiB (inferred) | `1580DAEC` |

Inferred capacities are based on NAND ID. All seven maps point to `0x40000`.
The captured targets are firmware, so the banners don’t prove the games still
boot. Apache Thunder’s Mario Kart DS capture predates the safe-mode conversion.
Its original main and spare CRCs and both anchor sectors were verified
before stripping the banners. A separate pre-modification NSMB dump prefix does show a game header there.
Its used map fits 128 MiB NAND, but the unused table tail extends beyond the
chip. Validate the used entries, not the entire table.

## Recovery

Apache Thunder recovered a cart with NAND ID `2555D5EC` from DSi SD using
that cart’s own original spare data. It booted afterward. That confirms the
recovery method on that cart, not a donor image or recovery from a fully wiped
block 0 with no backup.

Save whatever is still readable before writing. Force Restore skips the source
layout check. Readback verifies the bytes written, not that the cart will boot.
Block 0 does not contain the later firmware or filesystem.

[nrioTool recovery guide](https://github.com/ApacheThunder/nrioTool/blob/main/docs/recover-a-bricked-cart.md)
