# Safe-mode USB compared with the PC dongle

The archived DSFlash2 0.3Z Burn path and N-Card safe mode both use USB Bulk-Only Transport with a 31-byte `USBC` command wrapper. Their vendor commands are different. Safe mode matches the **later NAND-oriented UsbDll.dll**, not the older Intel NOR writer. The later DLL also contains two 8051 images identified as `DSGBAFLSNDS NAND4 WRITER1.00` and `NAND5 WRITER1.00`. The 8051 NAND4 firmware and the safe-mode ARM9 code both emit an addressed `D1 54` Slot-1 command. This establishes a shared command family, not interchangeable firmware or equivalent access to every NAND region. [DSFlash2 0.3Z comparison](../dsflash2/) · [Original N-Card v25 package](https://linfoxdomain.com/nintendo/ds/dl/NCard_v1.45_v2.53_v25.zip)

| Operation | DSFlash2 0.3Z USB | Later NAND DLL and ExpressCard-style safe mode USB |
| --- | --- | --- |
| Read | `98` | `93` |
| Erase | `99` | `94` |
| Program | `62` | `95` |
| Verify | `9A` | `96` on page data. Safe mode reads via Slot-1 `D2` and sums the bytes. |

These are USB opcodes, not raw NAND commands. For example, USB `94` is the erase request, but the safe-mode ARM9 erase routine emits NAND bridge commands `D1 61 60`, `D1 52 …`, and `D1 61 D0`. USB `95` programs. Its address, payload length and write mode are separate fields.

## Which side provides ECC or spare bytes?

The answer depends on which write path is used:

- **Normal USB page write.** Windows `_nand_writepages` at `0x00403528` calls `0x00401c98` with write mode `0x0800` and sends main data only. The ExpressCard and 8 Gbit Fire Link safe-mode ROMs take that command through ARM9 `0x020021ac → 0x02005150 → 0x02001504`. The DS issues a `D1 61 80` program setup, sends four main-sector `D3` streams and commits via `D1 61 10`. There is no ECC calculation or standalone spare transfer in that traced host/ARM9 code. Without a physical NAND readback, this doesn't prove whether cartridge hardware adds anything to spare.
- **Special boot/logo write.** Windows helper `0x00403580` uses the same USB opcode 95 with a 0xA00-byte transfer. The safe-mode handler takes a different branch at ARM9 `0x020012d8`. In emulation it forwarded the first 2,048 main bytes and the next 64 host-supplied spare bytes exactly, using `D1 44` command frames. It did not calculate replacement ECC for those bytes. Spare records on these early boot pages include real boot data and must not be treated as ordinary ECC slots.

The ARM9 program and erase helpers in these two ROM samples reject addresses below `0x40000` and above `0xFC0000` in this command address space. The replay specifically checks that a program at zero is rejected. The DLL logo routine does send a page-zero request, so **finding its boot data does not imply stock safe mode will install it into block 0**. The alternate endpoint and permitted write conditions still need tracing. No cart or device was accessed by this test.

See [Stock USB updater write limits](WRITE-LIMITS.md) for the Windows write loop, the 256 MiB replay, and the unused logo exports.

## Who writes the save bytes?

The later Windows DLL export `_nand_writelogob` at x86 VA `0x004038e4` builds the `gao` prefix on the PC and selects its bytes before USB transfer. Four original-binary replays confirmed this mapping:

| DLL argument | Physical main prefix `0x0E/0x0F` |
| --- | --- |
| 1 | `60 00` |
| 2 | `6B 20` |
| 3 or default | `74 33` |

The simpler `_nand_writelogo` at `0x004036b4` fixes the pair to `74 33`. Both paths use the constant `CF` at prefix byte `0x13`. These DLL routines don't explain the observed `4F` variant. The three pairs correspond to the observed XMenu save command words, though the numeric argument conventions differ. We now know who constructs the pairs in this tooling. Which boot code or hardware consumes the prefix directly and which writer selected the values for each cart are still open. No nrioTool write behavior was changed. [Stock XMenu command reconstruction](../main-rom/source/xmenu.c) · [Bootleg comparison](../dsflash2/FINDINGS.md#raw-nand-comparison)

## Reproduce the trace

Use Python and Unicorn 2.1.4. Supply the stock DLL extracted from `nand_stable_25/UsbDll.dll` and either pinned ROM. The script checks input hashes, mocks the Windows transfer call, runs the original ARM9 command dispatcher with each write request, and captures the card commands with scripted FIFO/status responses. It never opens USB. No original binaries or dump data are included here. [ExpressCard safe-mode sample](https://github.com/m4x10187/fire-card-archive/blob/ced86434054e47dcca8d4e90efd25cc92f88d688/ExpressCard/Dumps/nrio_stage2.nds) · [8 Gbit Fire Link sample](https://github.com/m4x10187/fire-card-archive/blob/ced86434054e47dcca8d4e90efd25cc92f88d688/DS%20Fire%20Link/Dumps/8GBit/stage2.nds)

```sh
python -m pip install unicorn==2.1.4
python replay.py /path/to/UsbDll.dll /path/to/nrio_stage2.nds
```

[Follow-up on Apache Thunder’s packages and nrioTool spare replay](APACHE-SAMPLES.md).
