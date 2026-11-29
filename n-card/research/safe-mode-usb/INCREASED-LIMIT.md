# Apache's increased-limit stage2

Input: `Modded Stage2 Increased Limit.nds`, 86,016 bytes,
SHA-256 `1b62c0fbe496a88947820350e8cb3e998f9d1ea18dd5983c9cfb540a1783cb12`.
The ARM9 image starts at file offset `0x200` and loads at `0x02000000`.

The erase and both program helpers now compare the **starting NAND byte
address** to `0x06C00000` (108 MiB), inclusive. Stock ExpressCard and
Fire Link samples compare to `0x00FC0000` (15.75 MiB). This is a command
address cap, not an allowed input-file size. All three still reject
addresses below `0x40000`.

| ARM9 VA | Operation |
| --- | --- |
| `0x02000F8C` | Erase upper bound |
| `0x020012F4` | Program upper bound, explicit spare payload |
| `0x0200151C` | Program upper bound, main-only payload |

Between `0x02000F68` and `0x0200179F`, the only byte changes against
both stock samples are the six immediate bytes at these three sites.
The ROM has other differences outside that span. In particular, the
USB dispatcher and program callback moved by eight bytes, so the replay
uses the supplied ROM's actual entry points.

The erase path still narrows the page row to 16 bits after dividing
the byte address by 2,048. Both program paths still pack the column
and page components into a 32-bit value. Neither address encoder
was widened. The arithmetic in these helpers aliases at 128 MiB
and therefore also at 256 MiB if supplied higher addresses. This
particular build blocks both ranges before issuing commands. That
makes a larger-limit safe-mode revision a plausible source of the
reported behavior but does not establish why the original test
first observed the wrap at 256 MiB.

The offline replay checks the stock PC DLL's outbound address and
runs the supplied ARM9 erase and program paths with a mocked bus.
All three emit commands at the modified maximum, do not emit them
at the next page, and reject the tested points around 128 and
256 MiB. Neither the missing unlimited ROM nor a physical cart
was tested.
