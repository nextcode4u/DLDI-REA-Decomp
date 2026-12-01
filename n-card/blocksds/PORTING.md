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
  not preloaded file data.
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
Keep the command and FIFO code (`bus.c` and `fifo.c`) compiled as ARMv4T
ARM and the remaining C as Thumb. Link with position-independent
interworking veneers and check relocation, BSS size, and hardware
behavior when changing the build.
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

Host tests exercise relocated callbacks on an ARMv4T CPU model. Startup
with deliberately uncleared BSS, retry after a failed probe, and remount
after writes were tested with 64 and 128 pages per erase block. The dirty
and cleared runs produced identical NAND data and spare records. The
startup test lives in the full repository, outside the standalone build.

Thanks to lifehackerhansol for reviewing the build and pushing for normal
sections and BSS, and Apache Thunder for the hardware comparisons.
