#!/usr/bin/env python3
"""Generate artifacts from data/natives/*.json (Single Source of Truth).

Outputs:
  dist/natives.json          Single combined JSON DB
  dist/stats.json            Namespace & confidence statistics
  dist/natives.h             ViceHook C++ header wrappers
  dist/natives.lua           LuaLS-annotated stubs
  docs/NAMESPACES.md         Markdown table of all namespaces & progress
  web/public/data/natives.json Web viewer dataset
  web/public/data/stats.json   Web viewer stats
"""

from __future__ import annotations

import json
import re
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILDS_PATH = ROOT / "data" / "builds.json"
NATIVES_DIR = ROOT / "data" / "natives"
DIST_DIR = ROOT / "dist"
DOCS_DIR = ROOT / "docs"
SITE_DATA_DIR = ROOT / "web" / "public" / "data"

CPP_KEYWORDS = {
    "alignas", "alignof", "and", "and_eq", "asm", "auto", "bitand", "bitor",
    "bool", "break", "case", "catch", "char", "class", "compl", "const",
    "constexpr", "continue", "default", "delete", "do", "double", "else",
    "enum", "explicit", "export", "extern", "false", "float", "for", "friend",
    "goto", "if", "inline", "int", "long", "mutable", "namespace", "new",
    "noexcept", "not", "nullptr", "operator", "or", "private", "protected",
    "public", "register", "return", "short", "signed", "sizeof", "static",
    "struct", "switch", "template", "this", "throw", "true", "try", "typedef",
    "typename", "union", "unsigned", "using", "virtual", "void", "volatile",
    "while", "xor", "register", "string", "object",
}

LUA_KEYWORDS = {
    "and", "break", "do", "else", "elseif", "end", "false", "for", "function",
    "goto", "if", "in", "local", "nil", "not", "or", "repeat", "return",
    "then", "true", "until", "while",
}

CPP_TYPE_MAP = {
    "void": "void",
    "bool": "BOOL",
    "int": "int",
    "uint": "uint32_t",
    "float": "float",
    "Entity": "Entity",
    "Ped": "Ped",
    "Vehicle": "Vehicle",
    "Object": "Object",
    "Cam": "Cam",
    "Blip": "Blip",
    "Hash": "Hash",
    "Vector3": "Vector3",
    "const char*": "const char*",
    "void*": "void*",
    "Any": "Any",
}

LUA_TYPE_MAP = {
    "void": "nil",
    "bool": "boolean",
    "int": "integer",
    "uint": "integer",
    "float": "number",
    "Entity": "integer",
    "Ped": "integer",
    "Vehicle": "integer",
    "Object": "integer",
    "Cam": "integer",
    "Blip": "integer",
    "Hash": "integer",
    "Vector3": "table",
    "const char*": "string",
    "void*": "lightuserdata",
    "Any": "any",
}


def safe_ident(name: str, keywords: set[str], fallback: str) -> str:
    ident = re.sub(r"[^A-Za-z0-9_]", "_", name)
    if not ident or ident[0].isdigit():
        ident = f"_{ident}" if ident else fallback
    if ident.lower() in keywords or ident in keywords:
        ident = f"{ident}_"
    return ident


def load_all() -> tuple[dict, list[dict]]:
    builds = json.loads(BUILDS_PATH.read_text(encoding="utf-8"))
    all_namespaces: list[dict] = []
    for path in sorted(NATIVES_DIR.glob("*.json")):
        all_namespaces.append(json.loads(path.read_text(encoding="utf-8")))
    return builds, all_namespaces


def compute_stats(builds: dict, namespaces: list[dict]) -> dict:
    total = 0
    conf_total: Counter[str] = Counter()
    documented_total = 0
    with_evidence_total = 0
    ns_stats = []

    for ns_doc in namespaces:
        ns = ns_doc["namespace"]
        entries = ns_doc["natives"]
        c = Counter(e["confidence"] for e in entries)
        verified = sum(v for k, v in c.items() if k.startswith("verified-"))
        named = len(entries) - c["unnamed"]
        documented = sum(1 for e in entries if e["description"].strip())
        with_evidence = sum(1 for e in entries if "Source:" in e["notes"])

        total += len(entries)
        documented_total += documented
        with_evidence_total += with_evidence
        conf_total.update(c)

        ns_stats.append(
            {
                "namespace": ns,
                "total": len(entries),
                "named": named,
                "verified": verified,
                "corroborated": c["corroborated"],
                "inferred": c["inferred-high"] + c["inferred-medium"],
                "guide": c["guide"] + c["guide-order-conflict"],
                "unnamed": c["unnamed"],
                "documented": documented,
                "with_evidence": with_evidence,
            }
        )

    verified_total = sum(v for k, v in conf_total.items() if k.startswith("verified-"))
    return {
        "default_build": builds["default_build"],
        "build_info": builds["builds"][builds["default_build"]],
        "total": total,
        "namespaces_count": len(namespaces),
        "verified": verified_total,
        "named": total - conf_total["unnamed"],
        "documented": documented_total,
        "with_evidence": with_evidence_total,
        "confidence": dict(sorted(conf_total.items())),
        "namespaces": ns_stats,
    }


def write_cpp_header(builds: dict, namespaces: list[dict], out_path: Path) -> None:
    b = builds["builds"][builds["default_build"]]
    lines = [
        "// Generated by scripts/build.py — do not edit manually.",
        "//",
        "// Data license: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "// Seed source: ScriptHook VI GTA VI NativeDB via 0x000NULL/vicehook",
        f"// Target build: {b['platform']} {b['version']} ({b['exe']}, PE timestamp {b['pe_timestamp']})",
        "//",
        "// Only entries tagged verified-* have been confirmed in-game.",
        "#pragma once",
        '#include "nativecaller.h"',
        "",
    ]

    for ns_doc in namespaces:
        ns_name = safe_ident(ns_doc["namespace"], CPP_KEYWORDS, "_UNNAMED")
        lines.append(f"namespace {ns_name} {{")
        used_names: Counter[str] = Counter()
        for e in ns_doc["natives"]:
            fn = safe_ident(e["name"], CPP_KEYWORDS, f"_{e['hash'][2:]}")
            used_names[fn] += 1
            if used_names[fn] > 1:
                fn = f"{fn}_{e['hash'][2:]}"
            ret_cpp = CPP_TYPE_MAP.get(e["return_type"], "Any")
            param_decls = []
            param_args = []
            used_p: Counter[str] = Counter()
            for idx, p in enumerate(e["params"]):
                pt = CPP_TYPE_MAP.get(p["type"], "Any")
                pn = safe_ident(p["name"], CPP_KEYWORDS, f"p{idx}")
                used_p[pn] += 1
                if used_p[pn] > 1:
                    pn = f"{pn}_{idx}"
                param_decls.append(f"{pt} {pn}")
                param_args.append(pn)

            comment = f"// {e['hash']} | {e['confidence']}"
            if e["verified_in_game"]:
                comment += " [verified]"
            lines.append(f"\t{comment}")
            if e["description"]:
                for dline in e["description"].splitlines():
                    lines.append(f"\t// {dline}")

            args_join = ", ".join([f"{e['hash']}ull"] + param_args)
            sig = ", ".join(param_decls)
            if ret_cpp == "void":
                lines.append(f"\tstatic inline void {fn}({sig}) {{ vh::invoke<void>({args_join}); }}")
            else:
                lines.append(
                    f"\tstatic inline {ret_cpp} {fn}({sig}) {{ return vh::invoke<{ret_cpp}>({args_join}); }}"
                )
        lines.append("}")
        lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")


def write_lua_stubs(builds: dict, namespaces: list[dict], out_path: Path) -> None:
    b = builds["builds"][builds["default_build"]]
    lines = [
        "---@meta",
        "-- Generated by scripts/build.py — do not edit manually.",
        "-- Data license: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        f"-- Target build: {b['platform']} {b['version']} (PE timestamp {b['pe_timestamp']})",
        "",
    ]
    for ns_doc in namespaces:
        ns_name = safe_ident(ns_doc["namespace"], LUA_KEYWORDS, "_UNNAMED")
        lines.append(f"{ns_name} = {{}}")
        for e in ns_doc["natives"]:
            fn = safe_ident(e["name"], LUA_KEYWORDS, f"_{e['hash'][2:]}")
            lines.append(f"--- `{e['hash']}` — confidence: `{e['confidence']}`")
            if e["description"]:
                for dline in e["description"].splitlines():
                    lines.append(f"--- {dline}")
            param_names = []
            for idx, p in enumerate(e["params"]):
                pn = safe_ident(p["name"], LUA_KEYWORDS, f"p{idx}")
                pt = LUA_TYPE_MAP.get(p["type"], "any")
                pdesc = f" {p['description']}" if p["description"] else ""
                lines.append(f"---@param {pn} {pt}{pdesc}")
                param_names.append(pn)
            ret_lua = LUA_TYPE_MAP.get(e["return_type"], "any")
            if ret_lua != "nil":
                lines.append(f"---@return {ret_lua}")
            lines.append(f"function {ns_name}.{fn}({', '.join(param_names)}) end")
            lines.append("")

    out_path.write_text("\n".join(lines), encoding="utf-8")


def write_namespaces_md(stats: dict, out_path: Path) -> None:
    b = stats["build_info"]
    lines = [
        "# Namespaces Overview",
        "",
        f"Target build: **{b['platform']} {b['version']}** (`{b['exe']}`, PE timestamp `{b['pe_timestamp']}`).",
        "",
        f"- **Total natives:** `{stats['total']:,}` across `{stats['namespaces_count']}` namespaces",
        f"- **Named:** `{stats['named']:,}` ({stats['named'] / stats['total'] * 100:.1f}%)",
        f"- **Verified in-game:** `{stats['verified']:,}`",
        f"- **With full description:** `{stats['documented']:,}`",
        f"- **With cited evidence notes:** `{stats['with_evidence']:,}` ({stats['with_evidence'] / stats['total'] * 100:.1f}%)",
        "",
        "> Generated automatically by `python scripts/build.py`. Do not edit by hand.",
        "",
        "| Namespace | Total | Verified | Corroborated | Inferred | Guide | Unnamed | Documented | With evidence |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in sorted(stats["namespaces"], key=lambda r: (-r["total"], r["namespace"])):
        ns = row["namespace"]
        lines.append(
            f"| [`{ns}`](../data/natives/{ns}.json) | {row['total']} | {row['verified']} | "
            f"{row['corroborated']} | {row['inferred']} | {row['guide']} | "
            f"{row['unnamed']} | {row['documented']} | {row['with_evidence']} |"
        )
    lines.append("")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    builds, namespaces = load_all()
    stats = compute_stats(builds, namespaces)

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    SITE_DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Compact combined dataset for tooling and web browser.
    combined = {
        "meta": {
            "build": stats["default_build"],
            "build_info": stats["build_info"],
            "license": "CC-BY-4.0",
            "total": stats["total"],
            "verified": stats["verified"],
            "named": stats["named"],
            "documented": stats["documented"],
            "with_evidence": stats["with_evidence"],
            "confidence": stats["confidence"],
        },
        "namespaces": [ns_doc["namespace"] for ns_doc in namespaces],
        "natives": [
            {
                "h": e["hash"],
                "n": e["name"],
                "ns": e["namespace"],
                "c": e["confidence"],
                "v": e["verified_in_game"],
                "r": e["return_type"],
                "ac": e["args_cells"],
                "rc": e["ret_cells"],
                "p": e["params"],
                "b": e["builds"],
                "s": e["source"],
                "d": e["description"],
                "rd": e["return_description"],
                "no": e["notes"],
                "ex": e["examples"],
                "t": e["tags"],
            }
            for ns_doc in namespaces
            for e in ns_doc["natives"]
        ],
    }

    combined_path = DIST_DIR / "natives.json"
    combined_path.write_text(json.dumps(combined, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")

    stats_path = DIST_DIR / "stats.json"
    stats_path.write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    write_cpp_header(builds, namespaces, DIST_DIR / "natives.h")
    write_lua_stubs(builds, namespaces, DIST_DIR / "natives.lua")
    write_namespaces_md(stats, DOCS_DIR / "NAMESPACES.md")

    shutil.copyfile(combined_path, SITE_DATA_DIR / "natives.json")
    shutil.copyfile(stats_path, SITE_DATA_DIR / "stats.json")

    print(
        f"BUILD OK: {stats['total']} natives -> dist/natives.json, dist/natives.h, "
        f"dist/natives.lua, docs/NAMESPACES.md, web/public/data/."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
