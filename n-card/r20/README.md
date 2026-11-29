# devkitARM r20 build

This build uses GCC 4.1.1 and an era-compatible libnds in the standard devkitPro directory layout. It preserves the historical startup objects, global offset table, and register usage needed for an exact reference match. [Archived r20 toolchain](https://wii.leseratte10.de/devkitPro/devkitARM/r20%20%282007%29/)

Run these commands from `n-card/`.

```sh
make -C r20 DEVKITPRO=/path/to/r20-sdk
make -C r20 DEVKITPRO=/path/to/r20-sdk verify
make -C r20 DEVKITPRO=/path/to/r20-sdk UNIFIED=1
```

The first command builds the C reconstruction in `r20/build/`. The second builds the assembly-assisted reference in `r20/build/matching/` and checks it byte for byte. The third builds the unified writable variant in `r20/build/unified/`.

The original entry point, `make DEVKITPRO=…` from `n-card/`, delegates to the same rules but still produces files in `n-card/build/` for the existing comparison tools. On WSL the toolchain setup can call the Windows r20 tools directly. If you built before the folder reorganization, run `make clean` for each build variant you use to clear dependency files that point to the old source paths.
