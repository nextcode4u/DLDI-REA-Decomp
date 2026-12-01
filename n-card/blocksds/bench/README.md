# First write failure diagnostics

This is a hardware diagnostic for Asie's [DLDI benchmark](https://github.com/asiekierka/dldi-driver-benchmark).
It writes only through FAT to the benchmark's existing scratch path,
`fat:/benchmark_pad.bin`. The explicit path keeps the test on the DLDI
cart even if the launcher normally defaults to DSi SD.

Run the patched ROM without overwriting its embedded DLDI. Pick **Bench.
sequential writes** or **Bench. random writes** and leave the CPU setting
at its default ARM9. Photograph the top screen at the first error. It
shows the file operation, errno, file offset, and DLDI write counts.
When NRIO rejects a write it also shows the first rejected LBA, sector
count, capacity, and the failure category. NAND status, if present, is
the first failed NAND status seen inside that request, not necessarily
the last retry. If there are zero DLDI write calls, the failure happened
before any sector write reached this driver.

The stock benchmark creates an 8 MiB pad if it is missing but does not
check the length of an existing pad. It also ignores seek and close errors.
A truncated pad is one possible cause, especially with BlocksDS's file
lookup cache, which prevents a file from growing. That remains a separate possibility for failures during fresh pad creation.

The first 512-byte write batch also reports live progress on the top screen.
If it stalls, photograph the stage (`fseek`, `fwrite`, or `fflush`), write
number, and file offset. This batch shows pass/fail only because refreshing
the progress display would skew its timing. The display does not change
DLDI code or add waits to the cartridge bus.

## Hardware results

Apache Thunder tested sequential writes on a physical N-Card. Live progress
showed that the first 512-byte batch was still advancing even when it looked
stuck. It eventually passed.

| Driver | C buffer size | Sequential write size | Reported result |
| --- | ---: | ---: | --- |
| BlocksDS NRIO | 0 | 1 KiB | 16.998 KB/s |
| BlocksDS NRIO | 4096 | 1 KiB | About 1.1 MB/s |
| BlocksDS NRIO | 4096 | 512 bytes | Passed in a few seconds. Live trace does not report throughput. |
| Reported as stock NRIO, exact version unverified | 4096 | 1 KiB | 9.004 KB/s |

For sequential writes, set **C buffer size** to **4096** from the benchmark
menu. Highlight the setting and press **A** to cycle through 0, 512, 1024,
2048, and 4096. Then select **Bench. sequential writes** and use the same
`benchmark_pad.bin` for repeat tests.

Apache initially reported 1.219 MB/s for 512-byte sequential writes on a
setup that turned out to still have an earlier DLDI installed. He also
reported 4.162 KB/s for a 512-byte run, but the exact driver build and
buffer setting for that capture were not established. The live trace build
does not give a 512-byte speed, so neither figure has a matching result
from that build.

Apache clarified that the figures he was comparing between builds were
for 1 KiB writes. The follow-up was 8.368 KB/s, close to the earlier
9.004 KB/s observation. Those two runs do not establish a meaningful
driver speed difference.

Changing the buffer setting sped up the tested sequential workload without
a driver change. The stock and BlocksDS numbers are individual observations,
not a controlled driver comparison. For that comparison, use the same
benchmark ROM, cart, pad file, and settings, and swap only the DLDI. This
does not establish the same improvement for random writes or a fresh pad.

## Build

Run these commands from `n-card/blocksds` with BlocksDS and Wonderful installed.

```sh
make TRACE=1
git clone https://github.com/asiekierka/dldi-driver-benchmark.git benchmark
git -C benchmark checkout 2c3bd5013207d33fa0a3a75387d8d1e2d2e0a8a6
git -C benchmark apply --unidiff-zero ../bench/benchmark-diagnostics.patch
cp source/dldi/bench_trace.h benchmark/source/nrio_bench_trace.h
make -C benchmark -f Makefile.blocks BINDIRS= GFXDIRS= AUDIODIRS=
cp benchmark/dldi_benchmark_blocksds.nds nrio-write-diagnostics.nds
"${BLOCKSDS:-/opt/blocksds/core}/tools/dldipatch/dldipatch" patch \
  build-trace/nrio.dldi nrio-write-diagnostics.nds
```

In the full checkout, `make TRACE=1 test` exercises the trace in emulation.
A normal `make` produces the unchanged, noninstrumented homebrew driver.

## Direct Write hardware results

Sequential comparison on the same physical N-Card and pad file, with ARM9
selected and a 4096-byte C buffer. Stock uses the original driver with
relocation corrected. All figures are as displayed by the benchmark.

| Request size | Direct Write | Stock |
| --- | ---: | ---: |
| 2 MiB read | 4.217 MB/s | 4.276 MB/s |
| 512-byte write | 1.079 MB/s | 1.176 MB/s |
| 1 KiB write | 1.951 MB/s | 2.067 MB/s |
| 1 MiB write | 1.546 MB/s | 1.615 MB/s |

Direct Write is the fastest tested reconstruction in this comparison. It
uses the ARM command and FIFO routines, shifts and exact zone arithmetic
for block mapping, and passes aligned write sectors directly to the FIFO.
An unaligned sector still uses the scratch buffer. The driver does not
add a write cache or remove transfer timeouts.

A separate instrumented run of the 1 KiB row measured roughly 259 ms for
Direct Write and 246 ms for stock. Both spent 96 ms inside NAND-ready waits.
Page completion took 109 and 108 ms respectively, including those waits.
These readings overlap and do not explain the rest of the gap. Use the
uninstrumented results above for throughput comparisons.
