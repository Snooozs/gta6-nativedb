#!/usr/bin/env python3
"""Safely merge evidence-backed enrichment patches into data/natives/<NS>.json.

Never modifies confidence or verified_in_game; strictly validates hash, name,
parameter indices, example schema, and tags before writing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NATIVES_DIR = ROOT / "data" / "natives"
VALID_LANGS = {"cpp", "lua", "text"}
ALLOWED_ITEM_KEYS = {
    "hash",
    "name",
    "description",
    "return_description",
    "notes",
    "params",
    "examples",
    "tags",
}


def merge_text(existing: str, incoming: str) -> str:
    inc = (incoming or "").strip()
    if not inc:
        return existing
    cur = (existing or "").strip()
    if not cur:
        return inc
    if inc in cur:
        return cur
    return f"{cur} {inc}"


def apply_patch(namespace: str, patch_path: Path, dry_run: bool = False) -> tuple[int, int]:
    ns_path = NATIVES_DIR / f"{namespace}.json"
    if not ns_path.is_file():
        raise FileNotFoundError(f"Namespace file not found: {ns_path}")

    doc = json.loads(ns_path.read_text(encoding="utf-8"))
    by_hash = {e["hash"]: e for e in doc["natives"]}
    items = json.loads(patch_path.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise ValueError(f"{patch_path}: expected JSON array")

    applied = 0
    skipped = 0

    for item in items:
        if not isinstance(item, dict):
            skipped += 1
            print(f"  SKIP {namespace}: item is not an object", file=sys.stderr)
            continue
        unknown_keys = set(item) - ALLOWED_ITEM_KEYS
        if unknown_keys:
            skipped += 1
            print(f"  SKIP {namespace}: disallowed keys {sorted(unknown_keys)}", file=sys.stderr)
            continue
        h = str(item.get("hash", "")).strip().upper().replace("0X", "0x")
        entry = by_hash.get(h)
        if not entry:
            skipped += 1
            print(f"  SKIP {namespace}: unknown hash {h}", file=sys.stderr)
            continue

        item_name = str(item.get("name", "")).strip()
        if item_name and item_name != entry["name"]:
            skipped += 1
            print(f"  SKIP {namespace} {h}: name mismatch {item_name!r} != {entry['name']!r}", file=sys.stderr)
            continue

        changed = False
        for field in ("description", "return_description", "notes"):
            val = item.get(field)
            if isinstance(val, str) and val.strip():
                merged = merge_text(entry[field], val)
                if merged != entry[field]:
                    entry[field] = merged
                    changed = True

        # Update parameter names/descriptions where indices match.
        for p_patch in item.get("params") or []:
            idx = p_patch.get("index")
            if not isinstance(idx, int) or idx < 0 or idx >= len(entry["params"]):
                continue
            target_p = entry["params"][idx]
            pname = str(p_patch.get("name", "")).strip()
            pdesc = str(p_patch.get("description", "")).strip()
            if pname and pname.replace("_", "").isalnum() and not pname[0].isdigit():
                if target_p["name"] != pname:
                    target_p["name"] = pname
                    changed = True
            if pdesc:
                merged_pd = merge_text(target_p["description"], pdesc)
                if merged_pd != target_p["description"]:
                    target_p["description"] = merged_pd
                    changed = True

        # Append unique examples.
        existing_codes = {(ex["lang"], ex["code"].strip()) for ex in entry["examples"]}
        for ex in item.get("examples") or []:
            lang = str(ex.get("lang", "")).strip().lower()
            code = str(ex.get("code", "")).strip()
            if lang in VALID_LANGS and code and (lang, code) not in existing_codes:
                entry["examples"].append({"lang": lang, "code": code})
                existing_codes.add((lang, code))
                changed = True

        # Merge unique lowercase tags.
        existing_tags = set(entry["tags"])
        for tag in item.get("tags") or []:
            t = str(tag).strip().lower()
            if t and t not in existing_tags:
                entry["tags"].append(t)
                existing_tags.add(t)
                changed = True

        if changed:
            applied += 1

    if not dry_run:
        ns_path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return applied, skipped


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("namespace", help="Namespace name, e.g. ENTITY")
    parser.add_argument("patch", help="Path to JSON array patch file")
    parser.add_argument("--dry-run", action="store_true", help="Validate and count changes without writing")
    args = parser.parse_args()
    applied, skipped = apply_patch(args.namespace.upper(), Path(args.patch), args.dry_run)
    suffix = " (dry-run)" if args.dry_run else ""
    print(f"{args.namespace.upper()}: applied={applied}, skipped={skipped}{suffix}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
