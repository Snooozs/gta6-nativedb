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

See [docs/NAMESPACES.md](docs/NAMESPACES.md) for the full per-namespace breakdown.

## Repository Layout

```text
data/
  builds.json              # Build metadata (PE timestamp, version)
  natives/<NAMESPACE>.json # Single Source of Truth (54 files, CC BY 4.0)
schema/
  native.schema.json       # JSON Schema (draft 2020-12)
scripts/
  import_vicehook.py       # Idempotent CC BY 4.0 upstream sync (preserves manual edits)
  validate.py              # Pure-stdlib strict schema & integrity validator
  build.py                 # Generates dist/, docs/NAMESPACES.md, and web/public/data/
web/                       # Minimal Next.js (App Router, static export) UI
tools/vicehook-tracer/     # Minimal MIT ViceHook C++ verifier template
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

## Licenses & Attribution

- **Data (`data/` and generated docs):** [CC BY 4.0](LICENSE-DATA) — seeded from ScriptHook VI's GTA VI NativeDB preserved under CC BY 4.0 in [0x000NULL/vicehook](https://github.com/0x000NULL/vicehook).
- **Tooling (`scripts/`, `web/`, `tools/`, `schema/`):** [MIT](LICENSE).
- Full attribution details: [NOTICE.md](NOTICE.md).

Not affiliated with Rockstar Games or Take-Two Interactive.
