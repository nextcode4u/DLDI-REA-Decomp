# FireLine Nds.exe and os.nds

These are the files from Apache Thunder's Old USB Software archive.
`Nds.exe` SHA-256 is
`24fa828cc5c26c4057be6f4716f017bec013879a23f00440bbd101c31bead583`.
`os.nds` SHA-256 is
`ba667e76c7c5fc5ddb89751474b1cae2faf441694325e1f6ce5bec8d01ed3b05`.

- The supplied quick-start manual describes **Only One** as single-game
  programming and **All In One** as multi-game programming. It treats
  kernel update as a separate action. `App.ini` specifies `OsName=os.nds`.
  The executable loads that key at `0x40BD7B` and the Update OS handler
  queues the configured filename as job 5 at `0x40DD18–0x40DD75`.
  The job reads the first OS placement pointer from NAND `0x80000`
  at `0x40407E` and uses that pointer for the initial destination
  at `0x404314`. It does not hardcode the OS destination to
  `0x40000`, `0x50000`, or `0x60000`.
- **Only One** (selection 0) is not the same as the conditional third
  option **Adv Only One** (selection 2). The latter sets the special
  write flag at `0x40E171` and takes the branch with initial payload
  candidate `0x20000` at `0x40410F`. At `0x404696` that branch calls
  the boot/logo writer with the save selector, then writes its index
  to `0x8000`. Ordinary **Only One** does not set this flag. The
  non-advanced Program path uses allocation metadata and a default
  first candidate of `0x200000`, subject to existing layout. This is
  a game-payload placement candidate, not the OS slot.
- The GUI layout code looks for the `00 53 49 43` directory signature
  at the block addressed by the first pointer read from NAND
  `0x84000`. It also writes OS and directory map data to the
  `0x80000` / `0x84000` pair (see `0x406255–0x40629A`).
  That gives a concrete read-only check for future FireLine raw
  captures. Do not infer these mappings for other flashers.
- `os.nds` is a different SRL from the text-mode DSGBA/NinjaPass menu.
  It has a `0x6C52C`-byte ARM9 payload loaded at `0x02290000` and
  contains menu-side save backup and load messages. The archive
  identifies the language pack manufacturer field as `USBNDS`,
  and the companion command-line banner calls itself FireLine.
  Neither identifies an individual author. The bundled **2006**
  About screen does not establish the firmware's release date
  relative to all uDisk versions.

## The archived safe-mode ROM also has an address-packing limitation

The archive calls the safe-mode payload `safe.bin`, although its
header is that of a bootable DS image. Running the original ARM9
entry points `0x020009C8` (erase), `0x02000D38` (program) and
`0x02000F64` (program) in Unicorn showed the same stock range as
the later safe-mode ROMs checked earlier. The first NAND command was
reached at `0x40000` and `0xFC0000`. The routines returned before
issuing a command at zero, `0x3F800`, `0xFC0800`, and the three
test addresses around 256 MiB.

The older safe ROM does have an alias in the arithmetic behind that
guard. Running only its packing instructions with no cart accesses
produced the same packed value for `0x40000`, `0x08040000` and
`0x10040000`. The 32-bit shift drops enough bits to alias at
128 MiB too, not just at 256 MiB. That makes the patched ROM's address
path a plausible source of a wrap. It does not prove the observed
256 MiB behavior, since the stock guard blocks those requests and
Apache's exact wrap-test ROM has not been compared.

## NSMB cart hardware follow-up

Apache Thunder's 128 MiB NSMB cart was already modified to boot XuluMenu.
The following observations are about that cart and the FireLine 1.5 GUI,
not a stock factory layout.

- **Only One:** The raw dump has a map at `0x80000` with 448 successive
  16 KiB entries from `0x200000` through `0x8FC000` inclusive. Apache
  extracted Bomberman from the full NAND dump using the ROM header's
  used-size field and reported a byte-for-byte match with his input.
  The 7 MiB allocation is larger than the used ROM data. The primary
  boot table at `0x8000` matches his original NSMB dump.
- **All In One / Format:** Apache captured a 48-entry OS map at
  `0x80000` starting at `0x220000` and a 768 KiB `fireline-os.nds`
  through nrioTool. The dumped OS matches the bundled `os.nds` for
  all 720,561 source bytes. The remaining 65,871 bytes are `FF`.
  The GUI still reported that it could not find the OS. This confirms
  the OS image landed on NAND even though the whole setup did not work.
  No successful multi-game install was observed. The next screenshots
  from the full dump show eight 16 KiB directory entries at `0x84000`
  starting at `0x200000`. The first mapped sector starts with the exact
  `00 53 49 43` marker. The directory spans 128 KiB and its last block
  ends immediately before the OS at `0x220000`.
- **After boot:** Apache reported the OS dump option disappearing after
  launching the cart. nrioTool requires both a known OS header through
  the `0x80000` map and a `00 53 49 43` directory header through the
  `0x84000` map, along with 48 valid, ordered OS entries. The Windows
  GUI also checks the FireLine directory signature. The signature in the
  full dump does not establish what the app received over USB or what
  nrioTool read after the later boot. No paired before/after reads of
  both maps and their destinations were supplied.
  The cart's `0x40000` boot layout and whether standalone safe mode is
  required remain separate hypotheses.
- **Chip ID:** The `1D80F1AD` row Apache highlighted is also in the
  archived root `sys.ini`. It says `CP=1, AD=4, BS=7, CE=0`, consistent
  with 128 MiB and 128 KiB erase blocks. This does not establish which
  software revisions share that chip table.
- **DSFlash2 0.3Z:** Apache's RAR is byte-for-byte the archive from the
  [earlier NOR reconstruction](../dsflash2/). Its Intel-style flash
  programming path fits the Slot-2 theory. This is not the same
  Windows program as the FireLine GUI and does not explain how the
  latter reads the directory.
