#!/usr/bin/env python3
"""Strict pure-stdlib validator for data/natives/*.json and data/builds.json."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILDS_PATH = ROOT / "data" / "builds.json"
NATIVES_DIR = ROOT / "data" / "natives"

HASH_RE = re.compile(r"^0x[0-9A-F]{16}$")
RVA_RE = re.compile(r"^0x[0-9A-F]+$")
NS_RE = re.compile(r"^[A-Z0-9_]+$")

TOP_KEYS = {"namespace", "build", "source", "license", "natives"}
ENTRY_KEYS = {
    "hash",
    "name",
    "namespace",
    "confidence",
    "verified_in_game",
    "return_type",
    "args_cells",
    "ret_cells",
    "params",
    "builds",
    "source",
    "description",
    "return_description",
    "notes",
    "examples",
    "tags",
}
PARAM_KEYS = {"name", "type", "description"}
BUILD_KEYS = {"rva", "pe_timestamp"}
EXAMPLE_KEYS = {"lang", "code"}

CONFIDENCES = {
    "verified-descriptive",
    "verified-high",
    "verified-medium",
    "verified-deny",
    "corroborated",
    "inferred-high",
    "inferred-medium",
    "guide",
    "guide-order-conflict",
    "unnamed",
}
LANGS = {"cpp", "lua", "text"}


def main() -> int:
    errors: list[str] = []
    if not BUILDS_PATH.is_file():
        print("ERROR: data/builds.json missing", file=sys.stderr)
        return 1

    builds_data = json.loads(BUILDS_PATH.read_text(encoding="utf-8"))
    known_builds = set(builds_data.get("builds", {}).keys())
    if not known_builds:
        errors.append("data/builds.json defines no builds")

    files = sorted(NATIVES_DIR.glob("*.json"))
    if not files:
        print("ERROR: no namespace files under data/natives/", file=sys.stderr)
        return 1

    seen_hashes: dict[str, str] = {}
    conf_counts: Counter[str] = Counter()
    total = 0

    for path in files:
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{path.name}: invalid JSON: {exc}")
            continue

        if set(doc.keys()) != TOP_KEYS:
            extra = set(doc.keys()) - TOP_KEYS
            missing = TOP_KEYS - set(doc.keys())
            errors.append(f"{path.name}: top keys mismatch (extra={extra}, missing={missing})")
            continue

        expected_ns = path.stem
        if not NS_RE.match(expected_ns) or doc["namespace"] != expected_ns:
            errors.append(f"{path.name}: namespace field {doc['namespace']!r} != filename stem {expected_ns!r}")
        if doc["license"] != "CC-BY-4.0":
            errors.append(f"{path.name}: license must be 'CC-BY-4.0', got {doc['license']!r}")
        if doc["build"] not in known_builds:
            errors.append(f"{path.name}: unknown build {doc['build']!r}")

        natives = doc["natives"]
        if not isinstance(natives, list):
            errors.append(f"{path.name}: 'natives' must be a list")
            continue

        for idx, entry in enumerate(natives):
            loc = f"{path.name}[{idx}]"
            if not isinstance(entry, dict):
                errors.append(f"{loc}: entry must be an object")
                continue
            if set(entry.keys()) != ENTRY_KEYS:
                extra = set(entry.keys()) - ENTRY_KEYS
                missing = ENTRY_KEYS - set(entry.keys())
                errors.append(f"{loc}: keys mismatch (extra={extra}, missing={missing})")
                continue

            h = entry["hash"]
            if not isinstance(h, str) or not HASH_RE.match(h):
                errors.append(f"{loc}: invalid hash {h!r}")
            elif h in seen_hashes:
                errors.append(f"{loc}: duplicate hash {h} (already in {seen_hashes[h]})")
            else:
                seen_hashes[h] = path.name

            if entry["namespace"] != expected_ns:
                errors.append(f"{loc}: entry namespace {entry['namespace']!r} != {expected_ns!r}")

            conf = entry["confidence"]
            if conf not in CONFIDENCES:
                errors.append(f"{loc}: invalid confidence {conf!r}")
            else:
                conf_counts[conf] += 1
                expected_verified = conf.startswith("verified-")
                if entry["verified_in_game"] is not expected_verified:
                    errors.append(
                        f"{loc} ({h}): verified_in_game={entry['verified_in_game']} "
                        f"contradicts confidence={conf!r}"
                    )

            for field in ("name", "return_type", "source"):
                if not isinstance(entry[field], str) or not entry[field].strip():
                    errors.append(f"{loc}: {field} must be a non-empty string")

            for field in ("description", "return_description", "notes"):
                if not isinstance(entry[field], str):
                    errors.append(f"{loc}: {field} must be a string")

            for field in ("args_cells", "ret_cells"):
                val = entry[field]
                if val is not None and (not isinstance(val, int) or isinstance(val, bool) or val < 0):
                    errors.append(f"{loc}: {field} must be non-negative int or null")

            if not isinstance(entry["params"], list):
                errors.append(f"{loc}: params must be a list")
            else:
                for p_idx, param in enumerate(entry["params"]):
                    if not isinstance(param, dict) or set(param.keys()) != PARAM_KEYS:
                        errors.append(f"{loc}.params[{p_idx}]: invalid param keys")
                    elif not param["name"] or not param["type"] or not isinstance(param["description"], str):
                        errors.append(f"{loc}.params[{p_idx}]: invalid param values")

            if not isinstance(entry["builds"], dict) or not entry["builds"]:
                errors.append(f"{loc}: builds must be a non-empty object")
            else:
                for bkey, bval in entry["builds"].items():
                    if bkey not in known_builds:
                        errors.append(f"{loc}: unknown build key {bkey!r}")
                    if not isinstance(bval, dict) or set(bval.keys()) != BUILD_KEYS:
                        errors.append(f"{loc}.builds[{bkey}]: invalid keys")
                    elif not isinstance(bval["rva"], str) or not RVA_RE.match(bval["rva"]):
                        errors.append(f"{loc}.builds[{bkey}]: invalid rva {bval['rva']!r}")
                    elif not isinstance(bval["pe_timestamp"], int) or bval["pe_timestamp"] < 0:
                        errors.append(f"{loc}.builds[{bkey}]: invalid pe_timestamp")

            if not isinstance(entry["examples"], list):
                errors.append(f"{loc}: examples must be a list")
            else:
                for ex_idx, ex in enumerate(entry["examples"]):
                    if not isinstance(ex, dict) or set(ex.keys()) != EXAMPLE_KEYS:
                        errors.append(f"{loc}.examples[{ex_idx}]: invalid keys")
                    elif ex["lang"] not in LANGS or not isinstance(ex["code"], str) or not ex["code"].strip():
                        errors.append(f"{loc}.examples[{ex_idx}]: invalid lang or empty code")

            if not isinstance(entry["tags"], list) or any(not isinstance(t, str) or not t for t in entry["tags"]):
                errors.append(f"{loc}: tags must be a list of non-empty strings")

            total += 1

    if errors:
        print(f"VALIDATION FAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors[:50]:
            print(f"  - {err}", file=sys.stderr)
        if len(errors) > 50:
            print(f"  ... and {len(errors) - 50} more", file=sys.stderr)
        return 1

    verified_total = sum(v for k, v in conf_counts.items() if k.startswith("verified-"))
    print(
        f"VALIDATION OK: {total} natives across {len(files)} namespaces "
        f"(verified={verified_total}, corroborated={conf_counts['corroborated']}, "
        f"unnamed={conf_counts['unnamed']})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
