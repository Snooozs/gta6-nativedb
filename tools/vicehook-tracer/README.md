# ViceHook Targeted Native Verifier (Template)

Minimal MIT-licensed C++ `.asi` plugin template targeting [ViceHook](https://github.com/0x000NULL/vicehook)'s C API (`sdk/inc/main.h`).

## Safety Rules

- **Always test on a throwaway save.**
- **Never loop blindly through unknown natives.** Only run hashes you explicitly list in `verifier_queue.txt`.
- This template logs structured JSONL records to `nativedb-results.jsonl` beside the game executable/mods folder so verified findings can be reviewed before updating `data/natives/<NAMESPACE>.json`.

## Build

Copy `main.h`, `types.h`, and `ViceHook.lib` from the ViceHook SDK into `sdk/`, then build with MSVC x64:

```bat
cl /std:c++20 /O2 /LD /I sdk tracer.cpp sdk\ViceHook.lib /link /OUT:NativeVerifier.asi
```

## Queue Format (`mods\verifier_queue.txt`)

One entry per line (`#` comments allowed):

```text
# <64-bit hash> <int_arg0> <int_arg1> ...
0x2DFE46C8D8A0DAA1 0
```

Press **F11** in-game to run the next queued entry once and append the raw return cell(s) to `mods\nativedb-results.jsonl`.
