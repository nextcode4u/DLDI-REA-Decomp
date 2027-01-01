# Universal safe mode (experimental)

[Download safe-replacement.nds](https://raw.githubusercontent.com/nextcode4u/DLDI-REA-Decomp/main/n-card/recovery/safe-mode/universal/safe-replacement.nds) · [SHA-256](SHA256SUMS)

**Physical boot and USB recovery remain unverified.** Keep working safe mode in place. Back up block 0 before testing.

The same image supports two ARM7 boot signals, `1118027E` and `1918027E`, and includes the DSi relocation. In **Check Cart → Boot spare check**, ARM7 pages 1, 4 and 5 must all contain the same recognized boot record. Stop if they disagree.

**nrioTool 2.3 cannot use this file.** For that release, see the [model-specific downloads](../). The [development build](https://github.com/ApacheThunder/nrioTool/blob/093d211708bd204e39585d7331ae63010fafcb28/docs/safe-mode.md#convert-a-direct-boot-cart) builds this image during guided conversion. Leave `nrioFiles/safe-replacement.nds` absent to use the bundled image.

This 83,456-byte reference file matches both outputs of the [conversion and rollback test](https://github.com/ApacheThunder/nrioTool/blob/093d211708bd204e39585d7331ae63010fafcb28/tests/bundled-conversion.py) for 64- and 128-page erase blocks. It contains only the safe-mode ROM.
