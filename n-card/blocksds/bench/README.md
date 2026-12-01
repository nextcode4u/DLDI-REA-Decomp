# NRIO hardware benchmarks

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

To repeat the comparison, use the same [DLDI benchmark](https://github.com/asiekierka/dldi-driver-benchmark),
cart, and `benchmark_pad.bin` for both runs. Select ARM9, set **C buffer
size** to **4096**, and swap only the DLDI.
