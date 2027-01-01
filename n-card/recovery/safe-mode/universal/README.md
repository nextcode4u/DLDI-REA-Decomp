# Universal safe mode

[Download safe-replacement.nds](https://raw.githubusercontent.com/nextcode4u/DLDI-REA-Decomp/main/n-card/recovery/safe-mode/universal/safe-replacement.nds) · [SHA-256](SHA256SUMS)

**DSi cold boot verified on one 16 Gbit DS-Linker.** With XuluDisk already installed, the cart booted into XuluMenu after safe-mode replacement. Two EeviCart readbacks matched this download. All 163 sectors also matched through the startup map. This tested the `1918027E` route.

**ExpressCard** also passed an owner-reported hardware test. The ARM7 boot signal for that unit is unconfirmed.

Physical verification of the `1118027E` route, USB recovery and single-game cart conversion is still pending.

Keep working safe mode in place. Back up block 0 before testing.

The same image supports two ARM7 boot signals, `1118027E` and `1918027E`, and includes the DSi relocation. For direct-boot conversion, open **Check Cart → Boot spare check**. ARM7 pages 1, 4 and 5 must all contain the same recognized boot record. Stop if they disagree.

**nrioTool 2.3 cannot use this file.** For that release, see the [model-specific downloads](../). The [current nrioTool build](https://github.com/ApacheThunder/nrioTool/blob/ec2eca3887fe47b404b2cfece8fd4a6901129494/docs/safe-mode.md#convert-a-direct-boot-cart) builds this image during guided conversion. Leave `nrioFiles/safe-replacement.nds` absent to use the bundled image.

This 83,456-byte reference file matches both outputs of the [conversion and rollback test](https://github.com/ApacheThunder/nrioTool/blob/ec2eca3887fe47b404b2cfece8fd4a6901129494/tests/bundled-conversion.py) for 64- and 128-page erase blocks. It contains only the safe-mode ROM.
