# C++17 host reference (legacy model)

This directory contains the host-side C++17 reference implementation and
tests produced for the earlier Mr.SIM-derived reconstruction.

The STC8G firmware in `../sks` is now based on the **SKS (SuperKeitaiSim)**
source tree, so this C++ model does not yet mirror the SKS au/SoftBank/NTT
profile logic. Keil C51 cannot compile C++ and SDCC has no C++ frontend, so
this project is only a host simulator.

Build and run:

```bash
cmake -S . -B build
cmake --build build
./build/firmware_tests
```

A future port would translate `../sks/firmware/common/bridge.h` and
`profiles/*/component.inc` into the same `IHal`/`Firmware` structure.
