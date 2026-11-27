# DSFlash2 0.3Z flasher reconstruction

This is the early Windows DSFlash2 client, not `nrio-usb-disk` or the later `USBNDS.exe`. It reconstructs the image preparation routine, the Burn command sequence after setup, and selected functions in the dongle's 8051 writer in portable C. It is an offline reference, not a flash utility. There is no USB backend.

**The save-type result.** The GUI has labels for EEPROM 4K, EEPROM 64K and FLASH 2M. In the traced Add ROM path the item starts with save type 0. The Burn path takes the first item's filename and works on the ROM bytes. It neither passes the list item's save type into the image preparer nor sends a separate save-type argument in the traced erase/program/verify loop. The archived client also gates this Burn path on an Intel-type flash ID. We haven't found the NAND-specific programmer that generates the `gao` block-0 prefix. This build doesn't establish who sets those bytes or whether the ASIC reads them at startup.

## Build and check

On Linux or WSL, with a C compiler, Make and Python 3.9 or later:

```sh
make test
```

To compare against the original client, extract `dsflash2.exe` from the 0.3Z archive first, then run:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install unicorn==2.1.4
make compare EXE=/path/to/dsflash2.exe
# Optional, on a local logical ROM with the usual decrypted secure-area marker
make compare EXE=/path/to/dsflash2.exe ROM=/path/to/cart-rom.nds
```

The tested executable's SHA-256 is `24ee34db7a3944d3eaf3880c90732098dd28c02c7d7505d596d3404eaab7d38a`. The comparison runs individual x86 functions in Unicorn, not Windows or USB. It compares complete files for three synthetic ROMs and can optionally compare a local capture. The 8 MiB stock-ARM9 ExpressCard capture matched byte for byte. Five request cases match every byte the x86 code initializes. Their unused stack bytes are tracked with a mask, not presented as fixed wire fields. Three 8051 routines also match the C Port-0 command trace with scripted status reads. Live USB and full writer firmware were not tested. [Archived DSFlash2 0.3Z client](https://github.com/m4x10187/fire-card-archive/blob/ced86434054e47dcca8d4e90efd25cc92f88d688/Ultra%20FlashPass%20EX/Utilities/dsfls2_0.3Z.rar)

For offline use:

```sh
python3 tools/prepare_image.py /path/to/dsflash2.exe input.nds output.nds
python3 tools/inspect_bootleg.py /path/to/BootlegDumps.zip
```

The original executable, firmware, seed table, and cart dumps aren't bundled. The optional extractor checks the original executable's hash and produces local reference files from it. See [Findings and function map](FINDINGS.md).
