# First-stage boot code map

Addresses are for Apache Thunder's stock ExpressCard logical dump.
ARM9 is loaded at `0x02000000`; its entry point is `0x02000020`.
The first `0x800` bytes contain code and literals. The remaining
`0x3800` bytes of the declared load are zero in the three captures.

| Original address | Role |
| --- | --- |
| `02000020–020000F8` | Masks interrupts, initializes CP15, the MPU, TCM and mode stacks. Copies `0x20000` bytes from `02000000` to `02320000` and branches to the relocated entry at `023200FC`. |
| `020000FC–02000190` | Enables MPU/cache state, runs section-copy and clear helpers, initializes the heap pointer, calls relocated runtime init and the loader, then enters the BIOS reset path. |
| `02000194`, `020001B8` | Word-rounded clear and copy loops. |
| `02000260–02000374` and `020006C8–02000760` | Startup/shutdown glue, ARM/Thumb indirect-call stubs and constructor/destructor walking. |
| `02000378` | One-word cartridge command helper used by the three C1 calls. |
| `0200043C` | The `66` probe. It sets only byte 0 of the command register. The replay normalizes the previously latched unused bytes when comparing its frame. |
| `02000488` | Logical `B7` reader. Clock control and handoff are distinct literal loads in the original. |
| `0200058C` and `020005C8` | Clear interrupt state and signal the handoff. |
| `020005EC` | Configure the cartridge and read the next header and both processors' ranges before signaling. Mode selection comes from current ROM header `+8`. |
| `03800000–0380003F` | ARM7 stub. Clears IME and IE, waits on shared RAM, then loads the new PC. The final eight bytes are beyond the instructions and literal pool. |

The C model represents hardware transfers and memory stores with
callbacks. The bootstrap is separately represented as an ordered CP15, MMIO,
stack and relocation trace in `source/bootstrap.c`. It is not a real
console bootstrap, and the BIOS reset and compiler runtime glue are
documented rather than replayed. It bounds malformed ranges and
accepts callback failure, whereas the original can wait indefinitely.

## Stock XMenu launch landmarks

| Original address | Role |
| --- | --- |
| `02006194–02006200` | Walks FAT clusters and converts each `0x4000` chunk to a physical address. This path tries map storage in the `0x200000–0x2FFFFF` area. |
| `02009754–02009830` | Selected-game path builds and translates map entries and tries map storage in the `0x300000–0x3FFFFF` area. Both publish loops advance by `0x20000`. |
| `02034AC0` → Thumb `02010FDC` → `02012134` | Volume-to-physical address translation through the cached FTL. The model keeps the block lookup as a callback and reconstructs the page and sector arithmetic after lookup. |
| `02005AA0` | Sends three C1 words identifying the published map address. |
| `02009034` | Selected-game setup. Builds a `.SAV` path, handles save preparation, then reaches the mapping and command paths. |
| `02009858–0200995C` | First save-selector command pair. Code after this point may send an additional pair. |

The stock path does more than a ROM-only map. The full save-file lifecycle,
map publication writer, direct-boot bootleg save state, and any hardware
quirks still need separate work. The host model intentionally does not
publish a map or configure a console.
