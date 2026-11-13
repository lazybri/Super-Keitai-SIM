# Profile Ownership

Each directory is an independently selected firmware profile. No target includes
another target's data. `firmware_targets/<name>.c` includes that target's config
before composing `SuperKeitaiSim.c`.

- `config.h`: target ID, feature switches, missing IMSI input, module paths.
- `profile.h`: recovered ten-byte behavior record (four GSM profiles).
- `ef.h`: target-owned EF byte contents and lengths; au includes its file table.
- `stk.h`: target-owned welcome/REFRESH byte contents (four GSM profiles).
- `atr.h`: target-owned ATR settings; au has its fixed ATR, others use a shared
  physical ATR parser with a target-specific TA1 value.
- `component.inc`: target EF policy/entry component; au has its original router.

Common GPIO, delays, measured ETU and bit send/receive remain derived from the au
implementation. Shared session/state/T=0 behavior is in `firmware/common`.

Modules are composed into one translation unit intentionally: separate object
linking on 8051 would change placement/call overhead and the au timing baseline.
This is source ownership isolation, not a new byte-timing implementation.

Build all five: `./build_superkeitaisim.ps1`

Build one: `./build_superkeitaisim.ps1 -Target ntt_type1`

Build selected targets: `./build_superkeitaisim.ps1 -Target au,softbank_type2`

Change only `profiles/<name>/config.h` or its EF/ATR/STK headers to customize one
target. IMSI is still disabled until its eight actual configuration bytes are
provided. Do not edit another profile to customize a target.

STK display text is `SUPER KEITAI SIM V` followed by `SKS_VERSION`.
Common default in `firmware/common/version.h`: `#define SKS_VERSION "0.1.0"`.
Override it before including the target config (e.g. in one target's config.h)
to give a target a different version. BER/TLV and FETCH lengths follow the text
automatically; no NUL terminator is transmitted. AU has no STK display path.

The build records preprocessed dependencies, source hashes, arguments and image
hash in `build/superkeitaisim/manifest.json`. It rejects accidental inclusion of
another profile's files. Output remains Intel HEX mapped at 0x0000.

Architecture refactoring does not establish that the startup fix works on the
reported handset. Runtime card detection still needs target hardware feedback.
