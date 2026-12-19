# Contributing

Thank you for helping document GTA VI script natives accurately!

## Golden Rules

1. **Never fabricate behavior.** Do not mark a native as `verified-*` or set `verified_in_game: true` unless you actually tested it in-game and observed the behavior.
2. **No game files or decompiled dumps.** Only commit metadata (hashes, RVAs, parameter types/names, own descriptions, clean-room C++/Lua examples, and test notes).
3. **Edit the single source of truth only.** Modify `data/natives/<NAMESPACE>.json` — never edit generated files in `dist/` or `web/public/data/`.
4. **Always cite your basis** in `source` and `confidence`.

## Confidence Levels

| Value | Meaning |
|---|---|
| `verified-descriptive` | Tested in-game; exact behavior documented (descriptive name). |
| `verified-high` | Tested in-game; behavior matches name with high confidence. |
| `verified-medium` | Tested in-game; partial behavior confirmed. |
| `verified-deny` | Tested in-game; confirmed **not** to match the proposed name. |
| `corroborated` | Third-party name whose position in the code layout matches its C++ sort key. |
| `inferred-high` | Named from code layout bracket and signature (high likelihood, untested). |
| `inferred-medium` | Named from code layout bracket and signature (medium likelihood, untested). |
| `guide` | Third-party name without binary layout verification. |
| `guide-order-conflict` | Third-party name that contradicts code layout ordering. |
| `unnamed` | Only hash/RVA/cell count known (`_0x<HASH>`). |

## Local Workflow

```powershell
# 1. Edit data/natives/<NAMESPACE>.json (or import upstream updates)
python scripts/import_vicehook.py

# 2. Validate every namespace file strictly
python scripts/validate.py

# 3. Regenerate headers, Lua stubs, Markdown overview, and web viewer data
python scripts/build.py
```

## Verifying Natives In-Game

See [tools/vicehook-tracer/README.md](tools/vicehook-tracer/README.md) for a minimal ViceHook plugin template to safely test individual hashes on a **throwaway save**. Never loop blindly through unknown natives.
