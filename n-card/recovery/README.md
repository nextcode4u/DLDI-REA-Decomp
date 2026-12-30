# N-Card recovery

- **Start with [Apache Thunder’s nrioTool](https://github.com/ApacheThunder/nrioTool)** for on-console NAND diagnosis, backup, and repair. The [deprecated snapshot](nrioTool/) is kept for app-specific tests and source files used by the driver and recovery test suites.
- Use the [raw NAND toolkit](raw-nand/) for direct physical NAND access over USB. It includes the raw driver, recovery binaries, and hardware notes.
- [Host tests](tests/) exercise format, firmware detection, and bundled assets without writing to a real cart. See the linked tool guides for prerequisites and commands.
- The [block-0 archive](block0-archive/) lists reference images by cart layout, NAND geometry, and restore verification status.
- [DSi safe-mode downloads](safe-mode/) for nrioTool 2.3 include the matching ARM9 and ARM7 identifiers for each archived version.
