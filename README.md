# gta6-nativedb

Clean-room, validated, **single-source-of-truth** native database for **GTA VI** (Xbox Series X|S build `1.0.2.1`, PE timestamp `1794606036`), with automated generators for:

- **Minimal Next.js web UI** (`web/`) — clean monochrome dark design, instant search, namespace/confidence filters, one-click Hash / C++ / Lua copy (GitHub Pages static export)
- **ViceHook C++ header** (`dist/natives.h`)
- **LuaLS autocomplete stubs** (`dist/natives.lua`)
- **Combined JSON database & stats** (`dist/natives.json`, `dist/stats.json`)
- **Markdown namespace overview** ([docs/NAMESPACES.md](docs/NAMESPACES.md))
- **Targeted ViceHook verifier template** ([tools/vicehook-tracer/](tools/vicehook-tracer/README.md))

> **Clean-room notice:** This repository contains **no game binaries, no game assets, and no decompiled scripts**. Every entry carries an explicit `confidence` tag and `verified_in_game` flag — unverified natives are never presented as confirmed.

## Current Stats (`xboxsx-1.0.2.1`)

| Metric | Count |
| --- | ---: |
| Total natives | **6,829** |
| Namespaces | **54** |
| Named | **2,053** (30.1%) |
| Verified in-game (`verified-*`) | **62** |
| Corroborated (binary layout match) | **1,165** |
| Inferred (`inferred-high` / `inferred-medium`) | **223** |
| Guide (`guide` / `guide-order-conflict`) | **603** |
| Unnamed (`_0x<hash>`) | **4,776** |
| Documented (behavioral description) | **3,867** |
| With cited evidence notes (`Source: ...`) | **6,829** (100%, 54 namespaces) |

See [docs/NAMESPACES.md](docs/NAMESPACES.md) for the full per-namespace breakdown.

### Evidence-Backed Notes

Behavioral descriptions, parameter names, examples, quirks, and ABI notes are only added when supported by hand-written upstream documentation, source comments, in-game test logs, disassembly reports, or cited catalog metadata. Every entry carries explicit `Source: <repo>/<path>:<line> (commit ...)` or `Source: <url> (accessed ...)` citations in `notes` and is merged via `scripts/apply_enrichment.py` without changing `confidence` or `verified_in_game`.

Current enrichment draws from these public sources:

- [0x000NULL/vicehook](https://github.com/0x000NULL/vicehook) — MIT, `805f710`
- [ACDevkit/Kerosene](https://github.com/ACDevkit/Kerosene) — MIT, `3b33474`
- [letilav0/VISE](https://github.com/letilav0/VISE) — MIT, `1aba18c`
- [oakboat/gta6master](https://github.com/oakboat/gta6master) — MIT, `c003f0b`
- [KillianG/gta6-mod-sdk](https://github.com/KillianG/gta6-mod-sdk) — MIT, `f2386b2`
- [KillianG/gta6-cheat-menu](https://github.com/KillianG/gta6-cheat-menu) — MIT, `d2a3445`
- [VantaGTA6/natives](https://github.com/VantaGTA6/natives) — MIT, `96ec79d` (includes `ragetools/vi-natives` a8b3491 metadata; Vanta's NOTICE states permission was obtained from the ragetools authors)
- [RAGEngineer/GTAVI-Native-Database](https://github.com/RAGEngineer/GTAVI-Native-Database) — MIT, `1dd0778` (parameter names/signatures used as strict fallback where count/type-compatible)
- [openRAGE-org/gta6-natives](https://github.com/openRAGE-org/gta6-natives) — script-scan data under CC0 1.0 per its README/LICENSE, `1dbb94f` (only short factual `args`/`returns`/`calls`/`scripts` counts used)
- [SixExplorer per-native pages](https://sixexplorer.com/natives/) — accessed 2026-12-19 (only short factual signature/parameter metadata used; no code or prose copied)

All **6,829 natives across all 54 namespaces** now have at least one cited source. 3,867 entries have a full behavioral description; the remaining entries carry evidence-backed ABI/disassembly metadata, candidate identities, parameter information, or usage counts. For the 831 formerly unnamed `_0x...` entries, candidate catalog identities are documented in `notes` only — their database names were **not** renamed. In-game verification is still tracked separately by `verified_in_game` (62 entries); no behavior was invented from a native's name.

## Repository Layout

```text
data/
  builds.json              # Build metadata (PE timestamp, version)
  natives/<NAMESPACE>.json # Single Source of Truth (54 files, CC BY 4.0)
schema/
  native.schema.json       # JSON Schema (draft 2020-12)
scripts/
  import_vicehook.py       # Idempotent CC BY 4.0 upstream sync (preserves manual edits)
  apply_enrichment.py      # Safely merge evidence-backed docs/params/examples patches
  gen_queues.py            # Generate read-only starter verifier queues
  validate.py              # Pure-stdlib strict schema & integrity validator
  build.py                 # Generates dist/, docs/NAMESPACES.md, and web/public/data/
web/                       # Minimal Next.js (App Router, static export) UI
tools/vicehook-tracer/     # Minimal MIT ViceHook C++ verifier template + queues/
```

## Quick Start (Python 3.10+, zero extra packages)

```powershell
# Sync upstream CC BY 4.0 seed data (keeps any manual descriptions/examples)
python scripts/import_vicehook.py

# Validate all 54 namespace files strictly
python scripts/validate.py

# Generate headers, Lua stubs, Markdown overview, and web viewer data
python scripts/build.py

# Run the Next.js UI locally
cd web
npm install
npm run dev
```

## Enabling GitHub Pages

1. Go to **Settings → Pages** in your GitHub repository.
2. Under **Build and deployment → Source**, select **GitHub Actions**.
3. Every push to `main` validates the database, builds fresh artifacts (`gta6-nativedb-dist`), builds the Next.js static export, and deploys `web/out/` automatically via [.github/workflows/ci.yml](.github/workflows/ci.yml).
4. `.github/workflows/sync-upstream.yml` runs daily (06:00 UTC) or on manual dispatch: it imports any upstream updates from `0x000NULL/vicehook`, validates, rebuilds, commits changed `data/`/`docs/`, and redeploys Pages.

## Verifier Queues

Read-only starter checklists for namespaces with no in-game verified entries yet are generated by `python scripts/gen_queues.py` into [tools/vicehook-tracer/queues/](tools/vicehook-tracer/queues/) (`VEHICLE`, `WEAPON`, `CAM`, `TASK`). Copy the queue to `mods\verifier_queue.txt`, fill in real entity/handle arguments where required, and test on a **throwaway save** only.

## Licenses & Attribution

- **Data (`data/` and generated docs):** [CC BY 4.0](LICENSE-DATA) — seeded from ScriptHook VI's GTA VI NativeDB preserved under CC BY 4.0 in [0x000NULL/vicehook](https://github.com/0x000NULL/vicehook).
- **Tooling (`scripts/`, `web/`, `tools/`, `schema/`):** [MIT](LICENSE).
- Full attribution details: [NOTICE.md](NOTICE.md).

Not affiliated with Rockstar Games or Take-Two Interactive.
