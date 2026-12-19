#!/usr/bin/env python3
"""Import and normalize the CC BY 4.0 GTA VI NativeDB from 0x000NULL/vicehook.

Idempotent: re-running merges upstream updates while preserving hand-authored
descriptions, parameter names/descriptions, notes, examples, tags, and
manually verified entries.

Usage:
    python scripts/import_vicehook.py
    python scripts/import_vicehook.py --input path/to/natives-1794606036.json
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NATIVES_DIR = ROOT / "data" / "natives"
DEFAULT_URL = (
    "https://raw.githubusercontent.com/0x000NULL/vicehook/main/data/"
    "natives-1794606036.json"
)
DEFAULT_BUILD_KEY = "xboxsx-1.0.2.1"
SOURCE_ID = "scripthook-vi-nativedb-cc-by-4.0"

TYPE_MAP = {
    None: "void",
    "": "void",
    "void": "void",
    "bool": "bool",
    "boolean": "bool",
    "int": "int",
    "uint": "uint",
    "float": "float",
    "entity": "Entity",
    "ped": "Ped",
    "vehicle": "Vehicle",
    "object": "Object",
    "cam": "Cam",
    "blip": "Blip",
    "hash": "Hash",
    "vector3": "Vector3",
    "string": "const char*",
    "ptr": "void*",
    "any": "Any",
}

CONFIDENCE_RANK = {
    "verified-descriptive": 100,
    "verified-high": 95,
    "verified-medium": 90,
    "verified-deny": 90,
    "corroborated": 60,
    "inferred-high": 50,
    "inferred-medium": 40,
    "guide": 30,
    "guide-order-conflict": 20,
    "unnamed": 0,
}

VALID_NS_RE = re.compile(r"^[A-Z0-9_]+$")


def norm_hash(raw: str) -> str:
    val = int(str(raw).strip(), 16)
    return f"0x{val:016X}"


def norm_rva(raw: str) -> str:
    val = int(str(raw).strip(), 16)
    return f"0x{val:X}"


def norm_type(raw: object) -> str:
    if raw is None:
        return "void"
    key = str(raw).strip().lower()
    return TYPE_MAP.get(key, str(raw).strip())


def norm_namespace(raw: object) -> str:
    ns = str(raw or "_UNNAMED").strip().upper()
    if not VALID_NS_RE.match(ns):
        ns = re.sub(r"[^A-Z0-9_]+", "_", ns).strip("_") or "_UNNAMED"
    return ns


def load_existing() -> dict[str, dict]:
    existing: dict[str, dict] = {}
    if not NATIVES_DIR.exists():
        return existing
    for path in sorted(NATIVES_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for entry in data.get("natives", []):
            existing[entry["hash"]] = entry
    return existing


def merge_entry(old: dict | None, new: dict) -> dict:
    if old is None:
        return new

    merged = dict(new)

    # Preserve higher-confidence manual/verified status.
    old_conf = old.get("confidence", "unnamed")
    new_conf = new.get("confidence", "unnamed")
    if old.get("source") == "manual-in-game-test" and CONFIDENCE_RANK.get(old_conf, 0) >= CONFIDENCE_RANK.get(new_conf, 0):
        merged["confidence"] = old_conf
        merged["verified_in_game"] = bool(old.get("verified_in_game", False))
        merged["source"] = old["source"]
        if old.get("name") and not old["name"].startswith("_0x"):
            merged["name"] = old["name"]

    # Preserve any hand-authored docs/examples/notes/tags.
    for field in ("description", "return_description", "notes"):
        if old.get(field):
            merged[field] = old[field]
    for field in ("examples", "tags"):
        if old.get(field):
            merged[field] = old[field]

    # Preserve hand-named params and descriptions where lengths align.
    old_params = old.get("params", [])
    new_params = new.get("params", [])
    if len(old_params) == len(new_params):
        merged_params = []
        for op, np in zip(old_params, new_params):
            p = dict(np)
            if op.get("name") and not re.fullmatch(r"p\d+", op["name"]):
                p["name"] = op["name"]
            if op.get("description"):
                p["description"] = op["description"]
            merged_params.append(p)
        merged["params"] = merged_params

    # Merge multi-build RVA records.
    builds = dict(old.get("builds", {}))
    builds.update(new.get("builds", {}))
    merged["builds"] = dict(sorted(builds.items()))
    return merged


def fetch_source(input_path: str | None, url: str) -> dict:
    if input_path:
        return json.loads(Path(input_path).read_text(encoding="utf-8"))
    req = urllib.request.Request(url, headers={"User-Agent": "gta6-nativedb-importer/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Import CC BY 4.0 ViceHook NativeDB.")
    parser.add_argument("--input", help="Local path to natives-1794606036.json")
    parser.add_argument("--url", default=DEFAULT_URL, help="Upstream JSON URL")
    parser.add_argument("--build-key", default=DEFAULT_BUILD_KEY, help="Build key in data/builds.json")
    args = parser.parse_args()

    raw = fetch_source(args.input, args.url)
    build_info = raw.get("build", {})
    pe_ts = int(build_info.get("pe_timestamp", 1794606036))
    raw_natives = raw.get("natives", {})

    existing = load_existing()
    by_ns: dict[str, list[dict]] = defaultdict(list)
    seen_hashes: set[str] = set()
    skipped_dupes = 0

    for name, info in raw_natives.items():
        if not info.get("id") or not info.get("rva"):
            continue
        h = norm_hash(info["id"])
        if h in seen_hashes:
            skipped_dupes += 1
            continue
        seen_hashes.add(h)

        ns = norm_namespace(info.get("namespace"))
        conf = str(info.get("confidence") or "unnamed").strip()
        verified = conf.startswith("verified-")
        ret_type = norm_type(info.get("ret"))
        args_cells = int(info["args"]) if info.get("args") is not None else None
        raw_params = info.get("params") or []
        params = [
            {"name": f"p{idx}", "type": norm_type(pt), "description": ""}
            for idx, pt in enumerate(raw_params)
        ]

        notes = ""
        if conf == "verified-deny":
            notes = "Tested in-game upstream and confirmed NOT to match the proposed name."
        elif conf == "guide-order-conflict":
            notes = "Upstream flag: third-party name contradicts binary layout ordering."

        entry = {
            "hash": h,
            "name": str(name).strip(),
            "namespace": ns,
            "confidence": conf,
            "verified_in_game": verified,
            "return_type": ret_type,
            "args_cells": args_cells,
            "ret_cells": None if ret_type == "void" else (3 if ret_type == "Vector3" else 1),
            "params": params,
            "builds": {
                args.build_key: {
                    "rva": norm_rva(info["rva"]),
                    "pe_timestamp": pe_ts,
                }
            },
            "source": SOURCE_ID,
            "description": "",
            "return_description": "",
            "notes": notes,
            "examples": [],
            "tags": [],
        }

        merged = merge_entry(existing.get(h), entry)
        by_ns[merged["namespace"]].append(merged)

    # Keep any existing local-only natives not present in upstream.
    for h, old in existing.items():
        if h not in seen_hashes:
            by_ns[old["namespace"]].append(old)

    NATIVES_DIR.mkdir(parents=True, exist_ok=True)
    # Remove stale namespace files that no longer have entries.
    expected_files = {f"{ns}.json" for ns in by_ns}
    for path in NATIVES_DIR.glob("*.json"):
        if path.name not in expected_files:
            path.unlink()

    total = 0
    for ns in sorted(by_ns):
        entries = sorted(by_ns[ns], key=lambda e: (e["name"], e["hash"]))
        total += len(entries)
        payload = {
            "namespace": ns,
            "build": args.build_key,
            "source": SOURCE_ID,
            "license": "CC-BY-4.0",
            "natives": entries,
        }
        out_path = NATIVES_DIR / f"{ns}.json"
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        f"Imported {total} natives across {len(by_ns)} namespaces "
        f"(build={args.build_key}, skipped_dupes={skipped_dupes})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
