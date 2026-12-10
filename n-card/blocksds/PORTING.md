# Porting the NRIO DLDI

The public interface is the six standard DLDI callbacks in
`source/dldi/iointerface.h`. Start there when reviewing this driver.
`source/dldi/interface.c` checks requests and handles unaligned buffers.
`source/ftl/` maps logical sectors to NAND, `source/nand/` handles page
operations and ECC, and `source/card/` owns the Slot-1 command and FIFO
code. Each layer has its own declarations. The NAND page operation names
are shared by the page code and the FTL.

## Patching and runtime loading

- Use plain `make` and patch `build/nrio.dldi` into an app with at least a
  16 KiB slot. The driver still needs its BSS at runtime.
- Use the relocated callback pointers in the header. Don't assume startup is
  at a fixed offset or clear the application's BSS from the driver. When
  embedding, keep this separately linked DLDI image. Its linker symbols
  delimit its own workspace, not the host application's workspace.
- The driver advertises `FIX_BSS`. A loader should still honor that flag,
  even though this driver's startup has been tested with uncleared BSS.
  Copy a raw `.dldi` into the full reserved allocation before clearing BSS.
  A loader that copies the full reservation needs a padded source, such as
  a patched application's DLDI slot.
- Startup drops the old mount, read cursor, and bus fault. It validates
  the map and scans the spare markers for zone zero. The other zone
  caches are invalid until first use, then built the same way. Incomplete
  replacements are recovered from the on-flash markers without a NAND write
  during startup. The BSS holds ordinary reusable buffers and mapping state,
  not preloaded file data. Static storage reserves that memory in the driver
  slot but does not put zero bytes in the driver file.
- Give Slot-1 to the CPU executing the callbacks. Serialize calls to this
  driver and don't share the cart bus with another operation mid-transfer.
  When ARM7 serves ARM9 callers, the host handles buffer visibility and
  cache coherency. BlocksDS does this in its DLDI wrapper.
- Keep at least one 512-byte sector free if the host uses the tail of its
  DLDI slot for the default FAT cache. That is a BlocksDS integration
  detail, not part of the DLDI header format.

[GBATEK DLDI header](https://problemkaputt.de/gbatek.htm#dscartdldidriver) ·
[GBATEK Slot-1 registers](https://problemkaputt.de/gbatek.htm#dscartridgeioports) ·
[BlocksDS ARM7 guide](https://blocksds.skylyrac.net/docs/guides/dldi_arm7/)

## Integrating with DS-Homebrew/DLDI

Use its common BlocksDS DLDI header in place of `source/dldi/header.S`.
Our header already points directly at the six `DLDI_*` callbacks.
There is no interface struct or wrapper layer to strip out.
[DS-Homebrew's direct-callback change](https://github.com/DS-Homebrew/DLDI/commit/4de1c2e147f651b4a80778177d7d672a57e29621)

An application such as nrio-usb-disk can link hot routines into ARM9 ITCM
if it owns that memory. The standalone DLDI cannot assume the host's ITCM
layout or that it is running on ARM9. Keep ITCM placement in the app's build.
Keep the command, FIFO, and NAND transfer code (`bus.c`, `fifo.c`, and
`nand_transfer.c`) in ARM and the remaining C in Thumb. The sector ECC
loop uses `-O3` and stays out of line, so it cannot become Thumb when
integrated into a Thumb caller. Its parity helpers inline within ARM.
Link with position-independent interworking veneers and check relocation,
BSS size, and hardware behavior when changing the build.

The tuned source was also tested in lifehackerhansol's DLDI checkout at
`c354be4`, with that repository's common header and SDK linker script.
Its `.arm.c` build rule handles the three ARM files. Scope non-LTO builds
of those files and position-independent veneers to NRIO, leaving the other
drivers' settings alone. Keeping these ARM functions out of LTO also
keeps the NAND entry points available for the host test harness. This
configuration used 15,672 bytes including BSS, leaving 712 bytes in the
slot. It completed sequential reads and writes on hardware, but the
standalone build was slightly faster in that run (4.218 vs 4.181 MB/s
for 2 MiB reads). The standalone build remains the default.
[Integration baseline](https://github.com/lifehackerhansol/DLDI/commit/c354be400b79b49b9805e29eaf7f74121cae2f66)
[DS-Homebrew BlocksDS drivers](https://github.com/DS-Homebrew/DLDI/tree/master/blocksds)

## Open checks

- Test writes and readback after reboot with the Direct Write build in
  forced ARM7 mode on a cartridge. SDK dispatch tests verify CPU selection
  and Slot-1 ownership, not actual NAND timing. Keep ARM9 forced when
  comparing the existing throughput runs.
- The ordinary read path streams data without checking ECC. In internal
  page staging, the ECC correction result is currently ignored, including
  the uncorrectable case. Audit how to report failure during map reads and
  block copies before changing the write path. A useful next test is an
  injected two-bit page error that proves the bad data is neither
  accepted as a map nor copied with newly generated ECC.
- Confirm licensing and attribution before proposing an upstream
  contribution. Matching the archive's layout does not establish the
  license of the reconstruction.

## Verification of this port

The two supported erase block sizes determine the shifts used for NAND
geometry and zone map decoding. Neither needs a runtime divide, and the
current build has no `__aeabi_uidiv` or `__aeabi_idiv0` symbol. Constant
loop bounds still use ordinary C division for readability.

In a relocated ARMv4T/MMIO replay, a ready-FIFO sector write with ECC
used 2,351 instructions instead of 2,569. An ECC read used 1,875 instead
of 2,095. Plain reads were unchanged. All 4,162 ECC vectors matched,
including all single-bit inputs. These counts do not measure physical
bus or NAND wait times.

One hardware A/B run of the standalone build showed identical 2 MiB read
throughput (4.219 MB/s), and 1 KiB write throughput went from 1.943 to
1.978 MB/s. The observed write gain was about 1–2%, not yet a repeatability
result. Compiling all of the NAND transfer code at `-O3` cost space and
did not improve the replay. An ARM `-O3` correction routine saved only
five instructions in the matching-ECC case and added 112 bytes, so it
was left out. The SDIO CRC16 example is a useful build convention, not
the same algorithm as NAND ECC.
[SDIO CRC16 example](https://github.com/DS-Homebrew/DLDI/blob/master/blocksds/source/libcart/sdcrc16.arm.c)

Host tests exercise relocated callbacks on an ARMv4T CPU model. Startup
with deliberately uncleared BSS, retry after a failed probe, and remount
after writes were tested with 64 and 128 pages per erase block. The dirty
and cleared runs produced identical NAND data and spare records. The
startup test lives in the full repository, outside the standalone build.

Thanks to lifehackerhansol for reviewing the build and pushing for normal
sections and BSS, and Apache Thunder for the hardware comparisons.
