# Third-Party Notices & Attribution

`gta6-nativedb` contains **no game binaries, no game assets, no decompiled scripts, and no copyrighted Rockstar Games / Take-Two Interactive source code**.

## Seed Database — GTA VI NativeDB (CC BY 4.0)

The initial native table (6,829 entries for Xbox Series build `1.0.2.1`, PE timestamp `1794606036`)
is imported and transformed by `scripts/import_vicehook.py` from:

- **Source file:** `data/natives-1794606036.json` in [0x000NULL/vicehook](https://github.com/0x000NULL/vicehook)
- **Upstream origin:** ScriptHook VI's GTA VI NativeDB (`github.com/modpapi/scripthook-vi`, no longer online; `nativedb/db/1794606036/native_table_full.json`, commit `505c54a`), preserved unchanged under CC BY 4.0 in ViceHook (`data/LICENSE-nativedb`)
- **License:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- **Changes made here:** Split into one normalized JSON file per namespace (`data/natives/<NAMESPACE>.json`), added explicit `verified_in_game` flags matching upstream `verified-*` confidence ratings, added schema metadata, and generated C++ headers (`natives.h`), LuaLS stubs (`natives.lua`), Markdown namespace tables, and a static Next.js web browser (`web/`).

## External References (not vendored)

- [ragetools/vi-natives](https://github.com/ragetools/vi-natives) — referenced for comparison only; no prose or files are redistributed here.
- [OnlyMoisties/gta6-native-db](https://github.com/OnlyMoisties/gta6-native-db) — referenced for PS5 build context only; no files are redistributed here.
- [ACDevkit/Kerosene](https://github.com/ACDevkit/Kerosene) & [0x000NULL/vicehook](https://github.com/0x000NULL/vicehook) — MIT-licensed modding ecosystem referencing `ViceHook` C++/Lua plugin conventions.
- [VantaGTA6/natives](https://github.com/VantaGTA6/natives) — MIT-licensed GTA VI catalog that vendors `ragetools/vi-natives` a8b3491 metadata; referenced with permission noted in its NOTICE.
- [openRAGE-org/gta6-natives](https://github.com/openRAGE-org/gta6-natives) — script-scan metadata; README declares data CC0 1.0 and tools GPL-3.0-only; only short factual counts used.
- [SixExplorer native pages](https://sixexplorer.com/natives/) — public per-hash signature metadata referenced by URL; no explicit license, only short factual parameter/signature details used.

## Behavioral Notes & Examples (Public Sources, Not Vendored)

Enriched `description`, `return_description`, `notes`, parameter names/descriptions, and code examples in `data/natives/*.json` are summarized from hand-written documentation, source comments, test logs, and disassembly reports in:

- **0x000NULL/vicehook** (MIT), commit `805f710ec88268bcfafa006b5843202b76df142a`
- **ACDevkit/Kerosene** (MIT), commit `3b33474023b797f431e094f29b78ae6e6cb7239c`
- **letilav0/VISE** (MIT), commit `1aba18c143e96b9eda6b8170456d1e0fcbd5ec4c`
- **oakboat/gta6master** (MIT), commit `c003f0b8ef4bc71f987f0e8abea27a083e6603df`
- **KillianG/gta6-mod-sdk** (MIT), commit `f2386b29371d018e0b5a1eb479a899b830a5a404`
- **KillianG/gta6-cheat-menu** (MIT), commit `d2a34454860794560922e46b10cd19ef25a64946`
- **VantaGTA6/natives** (MIT), commit `96ec79da846e5d998b2756c4adfb2469f3d01db7` — includes `ragetools/vi-natives` commit `a8b3491` metadata (Vanta's NOTICE states permission obtained from ragetools authors; upstream repo has no LICENSE file)
- **RAGEngineer/GTAVI-Native-Database** (MIT), commit `1dd077842a0d169133ee51f91a26628f393de177` — parameter names/signatures used only where count/type-compatible with the database
- **openRAGE-org/gta6-natives** (script-scan data under CC0 1.0 per README/LICENSE), commit `1dbb94f3017eab03ec659878f9919cd479289e15` — only short factual script-scan counts (`args`, `returns`, `calls`, `scripts`) used
- **SixExplorer** per-native pages (`https://sixexplorer.com/natives/<hash>`, accessed 2026-12-19) — only short factual signature/parameter metadata used; no code or prose copied

Each enriched entry cites the exact upstream file and line range in its `notes` field (`Source: <repo>/<path>:<line> (commit <short-sha>).`) or the source URL (`Source: <url> (accessed 2026-12-19).`). Short code excerpts remain under their upstream MIT license and are attributed by those citations. No upstream repository files are vendored here, and no confidence rating or `verified_in_game` flag was changed by this enrichment. Later research rounds also cite newer commits of the same repositories (for example Kerosene `c5e0897`, VISE `0c4beea`, and vicehook `943d66f`); every `Source:` line records the exact commit it used.
