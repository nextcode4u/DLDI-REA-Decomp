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
- The driver needs only `FIX_BSS` in addition to ordinary header relocation.
  When loading a raw `.dldi` yourself, copy the file into a full-sized
  allocation and zero the BSS. A loader that copies a full reservation
  needs a padded source, such as a patched application's DLDI slot.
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

## Building a portable control in DS-Homebrew/DLDI

The callback names and `dldi_header.h` match the common BlocksDS header.
To try a local integration in a checkout of DS-Homebrew/DLDI, run the
following from this repository's `n-card/blocksds` directory. Set
`archive` to the path of a checkout that does not already have an NRIO
platform directory.

```sh
platform="$archive/blocksds/source/platform/nrio"
mkdir "$platform"
cp -r source/nrio.h source/card source/dldi source/ftl source/nand source/system "$platform/"
mv "$platform/dldi/dldi_header.h" "$platform/"
mv "$platform/system/divide.S" "$platform/system/divide.s"
rm "$platform/dldi/header.S" "$platform/card/fifo.c"
make -C "$archive/blocksds" PLATFORM=nrio
```

The common build supplies its own DLDI header. This recipe builds the
portable Thumb control path, not Direct Write. To integrate the tuned path,
keep `fifo.c`, define `NRIO_FAST_IO`, compile `bus.c` and `fifo.c` as ARMv4T
ARM rather than Thumb, and keep the interworking veneers position
independent. Run the relocation, size, and hardware checks for that build.
[DS-Homebrew BlocksDS drivers](https://github.com/DS-Homebrew/DLDI/tree/master/blocksds)

## Pico Loader

Use the ordinary 16 KiB DLDI for the launcher and homebrew filesystem path.
Pico Loader's ARM7 filesystem code copies and relocates an incoming driver,
and its DLDI class patches the target app's reserved slot. Standard
filesystem support does not provide retail ROM mapping or save patching.
The N-Card fork's `RETAIL_SAVE=1` build is a separate artifact for that
backend. Its `NRMP` and `NRSP` records are private, not extensions that
general DLDI consumers should read. Keep both integration paths separate.
[Pico Loader ARM7 DLDI transport](https://github.com/LNH-team/pico-loader/blob/develop/arm7/source/fat/dldi.cpp) ·
[Pico Loader patching code](https://github.com/LNH-team/pico-loader/blob/develop/arm7/source/loader/DldiDriver.cpp)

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

The default build matches the Direct Write driver used for the hardware
benchmark byte for byte. Host tests exercise the relocated callbacks on
an ARMv4T CPU model at two addresses. The SDK demo dispatch test checks
Auto, ARM7, and ARM9 selection. Pico Loader's upstream patcher was
tested separately with an earlier portable driver. These checks do not
prove retail boot or Direct Write's save behavior on a real Pico setup.

Thanks to lifehackerhansol for reviewing the build and pushing for normal
sections and BSS, and Apache Thunder for the hardware comparisons.
