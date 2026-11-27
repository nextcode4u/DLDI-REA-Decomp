# DSFlash2 findings and function map

## From the ROM list to the writer

| x86 VA | Role |
| --- | --- |
| `0x402a34` area, `0x402b2d` | Add ROM reads the file, derives a display title from its header and initializes the save-type slot to zero. |
| `0x40217c`, `0x40223a` | Build list item and choose display text from the type value in the incoming item's `+0x0c` field. |
| `0x402cdc`, `0x402d92`, `0x402fd3` | Take list index 0, read its filename and pad the transfer **length** to 128 KiB. The original allocates the rounded buffer and reads the actual file length into it. Its padding bytes aren't asserted by this reconstruction. |
| `0x406880` | Classify and prepare the logical ROM. No save-type input. |
| `0x403190`, `0x4033fa`, `0x403485` | Burn orchestration. Checks card-ID low half for `0x0fc2` and flash-ID high half for `0x0089`. |
| `0x406094`, `0x404ca0` | Install controller payloads. The first download runs the card checker, then a controller request and a reset precede the writer download. |
| `0x4036f7`, `0x40607c`, `0x40572c` | Erase loop starts at zero, strides by `0x20000`, command `99`. |
| `0x4038f2`, `0x406324`, `0x4054e0` | Program loop issues two command-`62` packets per erase unit. Each carries `0x10000` bytes with big-endian address and length. |
| `0x403b9a`, `0x40637c`, `0x405614`, `0x405590` | Verify requests `9A` per 128 KiB and compares the first response byte with the sum of all bytes modulo 256. |
| `0x4052a8` | Windows transport boundary used by the isolated reference tests. |

Host transfer offsets refer to the writer's address space. They do not locate a NAND partition or multigame menu. The C request model adds a fail-fast check for transport errors. In particular the x86 verify wrapper initializes the response to `FF FF` and doesn't use the transport return directly. The model doesn't reproduce Windows device enumeration, UI, wait timing, or hardware recovery.

## Image preparation

The native code reconstructs the Blowfish schedule, two-stage secure-area header encryption, deterministic padding, DS header edits and CRC16 updates. The seed comes from the supplied reference PE at file offset `0xce438`, not a ROM dump. If the secure area has a nonzero start but no decrypted marker, the client passes the input through. The original insufficiently guards a later 16 KiB copy. The C port requires a complete secure-area extent, `0x8000` total, before it reads it.

The nonzero fields at logical header offsets `0x0e` and `0x0f` enter preparation only as part of the four-byte game code at `0x0c`. They aren't the same as physical **NAND** offsets `0x0e` and `0x0f`. There is no observed conversion from a GUI save selection to the raw `gao` prefix in this build.

## Dongle firmware

The PE embeds two 8051 payloads consumed by the host's setup routines:

| Role | PE file offset of length | Length | Reset target |
| --- | --- | --- | --- |
| Checker | `0xcc3b8` | `0x1a7c` | `0x1196` |
| Writer | `0xcf508` | `0x1bee` | `0x13a5` |

In the writer, `0x14a1` sends an addressed `87` frame with two repeated data bytes. The entry at `0x14a5` allows two different bytes. `0x155e` samples two response bytes after an addressed `00` frame. The primitives at `0x198b` and `0x165a` issue `60 D0` and `20 D0` respectively, polling status bit 7. The latter additionally sends `50` and `FF`. `0x1933` issues `40`, writes a data word and polls. Together with the host's Intel-ID check, these are evidence for an Intel NOR-style programming path rather than a direct NAND page/OOB writer. The C models bound the poll. They don't implement all USB dispatch, mapping, destination selection, or dongle setup.

With a local copy of the executable and Dis51, the firmware analysis is reproducible:

```sh
python3 tools/extract_reference.py /path/to/dsflash2.exe build/reference
dis51 -l 0 3 0x14a1 0x14a5 0x155e 0x165a 0x1933 0x198b \
  < build/reference/writer.ihx > build/reference/writer.asm
```

## Raw NAND comparison

All eight samples in Apache Thunder's archive start with the same `gao` signature and have one of these byte pairs. The right column is from the separately traced stock XMenu command branches. A match isn't proof that the DSFlash2 GUI generated the pair or that the ASIC consumes it.

| Raw NAND `0x0e 0x0f` | Samples | XMenu command words |
| --- | ---: | --- |
| `74 33` | 4 | `0B740000`, `0C330000` |
| `6B 20` | 3 | `0B6B0000`, `0C200000` |
| `60 00` | 1 | `0B600000`, `0C000000` |

Both `74 33` and `6B 20` occur on 128 MiB carts, and the two 256 MiB samples have different pairs. This argues against the pair encoding capacity alone. Byte `0x13` is `4F` on all four 128 MiB observations and `CF` on all four 256 MiB or larger observations in this archive. `CF` does not distinguish those larger capacities. The DS Linker archive contains repeat captures, so eight backups are not eight independent measurements. The host didn't reveal how these values are written or the ASIC behavior. This does not add a write option to nrioTool.

To settle the remaining question, find a NAND-capable archival client that consumes a save setting or compare paired before/after captures on one cart with a verified writer. Do not infer a safe recovery value from the cart label or chip size alone.

**Follow-up.** The [safe-mode comparison](../safe-mode-usb/) found all three pairs in the later Windows `UsbDll.dll`, which writes them into the `gao` prefix before sending it. DSFlash2 0.3Z remains a separate NOR path.
