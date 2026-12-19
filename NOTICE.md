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
