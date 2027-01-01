# N-Card safe-mode downloads

**[Universal safe mode](universal/)** has been tested on DS-Linker and ExpressCard. Current nrioTool builds include it for guided conversion.

## nrioTool 2.3

Version 2.3 requires the model-specific files below.

**Converting a single-game cart?** Use the [direct-boot conversion guide](https://github.com/nextcode4u/flashcart-guides/blob/bf1525c83436bc1555350d769b1af4d9915742ed/docs/tutorials/ncard-conversion.md). Its two downloads are for the conversion procedure.

**Already have stock safe mode?** Back up block 0 and use **Patch safe mode for DSi** in nrioTool when available. That option uses the cart’s own firmware.

### Replacement files

Use these only for a matching safe-mode replacement. Prefer a verified backup from your own cart. In **Check Cart**, compare **Boot tables → Safe ARM9 CRC** and **Boot spare check → ARM7 p1, p4 and p5**. All three ARM7 entries must agree. Where versions share both values, check the original banner and source backup. If you cannot identify a match, stop.

| Original cart or banner | Safe ARM9 CRC | ARM7 | Download |
|---|---|---|---|
| [DS Fire Card / F-Card](../block0-archive/ds-fire-card-16gbit-disturbo.zip) | `9207EA03` | `1918027E` | [safe-replacement.nds](https://raw.githubusercontent.com/nextcode4u/DLDI-REA-Decomp/main/n-card/recovery/safe-mode/ds-fire-card-16gbit-disturbo/safe-replacement.nds) |
| [DS Linker](../block0-archive/ds-linker-16gbit-disturbo.zip) | `903B7B00` | `1918027E` | [safe-replacement.nds](https://raw.githubusercontent.com/nextcode4u/DLDI-REA-Decomp/main/n-card/recovery/safe-mode/ds-linker-16gbit-disturbo/safe-replacement.nds) |
| [DS Linker, early 8 Gbit](../block0-archive/ds-linker-8gbit-patched-safe-mode.zip) | `DCA3E6FC` | `1118027E` | [safe-replacement.nds](https://raw.githubusercontent.com/nextcode4u/DLDI-REA-Decomp/main/n-card/recovery/safe-mode/ds-linker-8gbit-patched-safe-mode/safe-replacement.nds) |
| [ExpressCard](../block0-archive/expresscard-16gbit-pre-udisk-145.zip) | `FC780ED2` | `1918027E` | [safe-replacement.nds](https://raw.githubusercontent.com/nextcode4u/DLDI-REA-Decomp/main/n-card/recovery/safe-mode/expresscard-16gbit-pre-udisk-145/safe-replacement.nds) |
| [N-Card, DS Fireline banner (16 Gbit)](../block0-archive/n-card-16gbit-disturbo.zip) | `BA78AB0B` | `1918027E` | [safe-replacement.nds](https://raw.githubusercontent.com/nextcode4u/DLDI-REA-Decomp/main/n-card/recovery/safe-mode/n-card-16gbit-disturbo/safe-replacement.nds) |
| [N-Card, DS Fireline banner (8 Gbit)](../block0-archive/n-card-8gbit-fireline-banner-janni9009.zip) | `903B7B00` | `1918027E` | [safe-replacement.nds](https://raw.githubusercontent.com/nextcode4u/DLDI-REA-Decomp/main/n-card/recovery/safe-mode/n-card-8gbit-fireline-banner-janni9009/safe-replacement.nds) |
| [NeoFlash MK5](../block0-archive/neoflash-mk5-16gbit-janni9009.zip) | `903B7B00` | `1918027E` | [safe-replacement.nds](https://raw.githubusercontent.com/nextcode4u/DLDI-REA-Decomp/main/n-card/recovery/safe-mode/neoflash-mk5-16gbit-janni9009/safe-replacement.nds) |
| [NeoFlash MK5 DX](../block0-archive/neoflash-mk5-dx-16gbit-sylverrez.zip) | `CA75352B` | `1918027E` | [safe-replacement.nds](https://raw.githubusercontent.com/nextcode4u/DLDI-REA-Decomp/main/n-card/recovery/safe-mode/neoflash-mk5-dx-16gbit-sylverrez/safe-replacement.nds) |

Save **one** matching file as `sd:/nrioFiles/safe-replacement.nds`. Follow the [nrioTool 2.3 replacement instructions](https://github.com/ApacheThunder/nrioTool/blob/2.3/docs/safe-mode.md#replace-or-reinstall-safe-mode). Keep the console powered and cancel if nrioTool reports a mismatch. Move the file out of `nrioFiles` before working on another cart.

### Verification

Each cart name links to the source capture. These files contain the mapped safe-mode ROM only. The extractor preserves the original ARM9 and banner, applies the DSi relocation to stock ARM7 code and retains recognized existing patches.

The files passed software replay with nrioTool 2.3 on simulated 64- and 128-page erase blocks. Physical compatibility with another cart is unverified. The Sunny Flash and other long ARM7 layouts are outside this set.

Run `python3 -B build.py` here to verify the archive and [output checksums](SHA256SUMS). Use `--write` to regenerate the files.
