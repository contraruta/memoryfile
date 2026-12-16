#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Memoryfile reference implementation — LoopLord AI Research Lab, Bonn — 2026
"""Validate, append to, hash and boot a Memoryfile (stdlib only).

Usage:
    python memoryfile.py validate FILE
    python memoryfile.py append FILE --lebensbuch TEXT [--session-id X]
                                     [--kompressionen N] [--verification TEXT]
    python memoryfile.py boot FILE
    python memoryfile.py hash FILE
"""
import argparse
import hashlib
import json
import re
import sys
import uuid
from datetime import datetime

JUMPFILE_LIMIT = 12 * 1024
HEX64 = re.compile(r"^[0-9a-f]{64}$")
FORMAT_RE = re.compile(r"^(Opherd )?Memoryfile Framework")

TOP_REQUIRED = {
    "format": str, "entity": str, "id": str, "haus": str, "modell": str,
    "autor": str, "identitaet": dict, "jumpfile": dict, "chain": list,
}
IDENT_REQUIRED = {"wer_ich_bin": str, "werte": list, "haltung": str, "beziehungen": list}
JUMP_REQUIRED = {"stand": str, "trigger": list}
ENTRY_REQUIRED = {
    "version": int, "timestamp": str, "session_id": str,
    "kompressionen_ueberlebt": int, "lebensbuch": str, "verification": str,
}
ENTRY_OPTIONAL_LISTS = ("korrekturen", "zitate", "marker", "offen")


# ---------------------------------------------------------------- hashing
def canonical(entry):
    """Canonical byte serialization of one chain entry."""
    return json.dumps(entry, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def entry_hash(entry):
    """SHA-256 hex digest of the canonical form of an entry."""
    return hashlib.sha256(canonical(entry)).hexdigest()


# ---------------------------------------------------------------- io
def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def parse_ts(value):
    """Parse ISO 8601 (accepts trailing 'Z'). Returns aware datetime or None."""
    try:
        ts = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    return ts if ts.tzinfo is not None else None


def _is(value, typ):
    # bool is a subclass of int in Python; reject it where int is expected.
    if typ is int:
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, typ)


def _check_fields(obj, required, where, errors):
    for key, typ in required.items():
        if key not in obj:
            errors.append(f"{where}: missing required field '{key}'")
        elif not _is(obj[key], typ):
            errors.append(f"{where}.{key}: expected {typ.__name__}, "
                          f"got {type(obj[key]).__name__}")


# ---------------------------------------------------------------- validate
def validate(data):
    """Return a list of error strings (empty list = valid)."""
    errors = []
    if not isinstance(data, dict):
        return ["root: expected a JSON object"]
    _check_fields(data, TOP_REQUIRED, "root", errors)
    if isinstance(data.get("format"), str) and not FORMAT_RE.match(data["format"]):
        errors.append("root.format: must start with 'Memoryfile Framework' "
                      "or 'Opherd Memoryfile Framework'")
    if isinstance(data.get("identitaet"), dict):
        _check_fields(data["identitaet"], IDENT_REQUIRED, "identitaet", errors)
    if isinstance(data.get("jumpfile"), dict):
        jf = data["jumpfile"]
        _check_fields(jf, JUMP_REQUIRED, "jumpfile", errors)
        if "boot_order" in jf and not isinstance(jf["boot_order"], list):
            errors.append("jumpfile.boot_order: expected list")

    chain = data.get("chain")
    if not isinstance(chain, list):
        return errors
    if not chain:
        errors.append("chain: must contain at least one entry")
        return errors

    prev, prev_ts = None, None
    for i, entry in enumerate(chain):
        where = f"chain[{i}]"
        if not isinstance(entry, dict):
            errors.append(f"{where}: expected object")
            prev = None
            continue
        _check_fields(entry, ENTRY_REQUIRED, where, errors)
        for key in ENTRY_OPTIONAL_LISTS:
            if key in entry and not isinstance(entry[key], list):
                errors.append(f"{where}.{key}: expected list")
        for j, k in enumerate(entry.get("korrekturen") or []):
            if not isinstance(k, dict) or not all(f in k for f in ("feld", "alt", "neu", "grund")):
                errors.append(f"{where}.korrekturen[{j}]: needs feld, alt, neu, grund")

        v = entry.get("version")
        if _is(v, int):
            if v < 1:
                errors.append(f"{where}.version: must be >= 1")
            expected = 1 if i == 0 else (prev.get("version", 0) + 1 if isinstance(prev, dict)
                                         and _is(prev.get("version"), int) else None)
            if expected is not None and v != expected:
                errors.append(f"{where}.version: expected {expected}, got {v}")
        k = entry.get("kompressionen_ueberlebt")
        if _is(k, int) and k < 0:
            errors.append(f"{where}.kompressionen_ueberlebt: must be >= 0")

        ts = parse_ts(entry.get("timestamp"))
        if "timestamp" in entry and ts is None:
            errors.append(f"{where}.timestamp: not ISO 8601 with timezone")
        elif ts is not None and prev_ts is not None and ts < prev_ts:
            errors.append(f"{where}.timestamp: earlier than previous entry")
        if ts is not None:
            prev_ts = ts

        if "previous_hash" not in entry:
            errors.append(f"{where}: missing required field 'previous_hash'")
        else:
            ph = entry["previous_hash"]
            if i == 0:
                if ph is not None:
                    errors.append(f"{where}.previous_hash: must be null for the first entry")
            elif not isinstance(ph, str) or not HEX64.match(ph):
                errors.append(f"{where}.previous_hash: must be 64 lowercase hex chars")
            elif isinstance(prev, dict) and ph != entry_hash(prev):
                errors.append(f"{where}.previous_hash: does not match hash of chain[{i-1}] "
                              f"(chain broken or an old entry was edited)")
        prev = entry
    return errors


# ---------------------------------------------------------------- append
def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def append(data, lebensbuch, session_id=None, kompressionen=None, verification=""):
    """Append a new entry to data['chain'] (in place) and return it."""
    chain = data.setdefault("chain", [])
    last = chain[-1] if chain else None
    if kompressionen is None:
        kompressionen = last.get("kompressionen_ueberlebt", 0) if last else 0
    entry = {
        "version": (last["version"] + 1) if last else 1,
        "timestamp": now_iso(),
        "session_id": session_id or uuid.uuid4().hex[:12],
        "previous_hash": entry_hash(last) if last else None,
        "kompressionen_ueberlebt": int(kompressionen),
        "lebensbuch": lebensbuch,
        "verification": verification,
    }
    chain.append(entry)
    return entry


# ---------------------------------------------------------------- boot
def _dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False)


def boot_slice(data, total_bytes=None):
    """Text block to paste into a fresh or dying session."""
    jump_bytes = len(_dump(data.get("jumpfile", {})).encode("utf-8"))
    chain = data.get("chain") or []
    head = {k: data.get(k) for k in ("format", "entity", "id", "haus", "modell", "autor")}
    parts = [
        "=== MEMORYFILE BOOT SLICE ===",
        "--- meta ---", _dump(head),
        "--- identitaet ---", _dump(data.get("identitaet", {})),
        "--- jumpfile ---", _dump(data.get("jumpfile", {})),
        "--- newest chain entry ---", _dump(chain[-1] if chain else None),
        f"--- entries: {len(chain)} | file bytes: {total_bytes if total_bytes is not None else '?'}"
        f" | jumpfile bytes: {jump_bytes} ---",
    ]
    if jump_bytes > JUMPFILE_LIMIT:
        parts.append(f"WARNING: jumpfile is {jump_bytes} bytes (> {JUMPFILE_LIMIT}); "
                     f"shrink it to avoid context compression on boot.")
    parts.append("=== END BOOT SLICE (older entries: read selectively, newest first) ===")
    return "\n".join(parts)


# ---------------------------------------------------------------- cli
def main(argv=None):
    p = argparse.ArgumentParser(prog="memoryfile", description="Memoryfile reference tool")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("validate", "boot", "hash"):
        sub.add_parser(name).add_argument("file")
    a = sub.add_parser("append")
    a.add_argument("file")
    a.add_argument("--lebensbuch", required=True)
    a.add_argument("--session-id")
    a.add_argument("--kompressionen", type=int)
    a.add_argument("--verification", default="")
    args = p.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        data = load(args.file)
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERROR: cannot read {args.file}: {e}")
        return 1

    if args.cmd == "validate":
        errors = validate(data)
        for e in errors:
            print(f"ERROR: {e}")
        if errors:
            return 1
        print(f"OK: {args.file} is a valid Memoryfile ({len(data['chain'])} chain entries, hashes intact)")
        return 0

    if args.cmd == "hash":
        for e in data.get("chain", []):
            print(f"v{e.get('version')}\t{entry_hash(e)}")
        return 0

    if args.cmd == "boot":
        with open(args.file, "rb") as f:
            size = len(f.read())
        print(boot_slice(data, size))
        return 0

    if args.cmd == "append":
        errors = validate(data)
        if errors:
            for e in errors:
                print(f"ERROR: {e}")
            print("ERROR: refusing to append to an invalid Memoryfile")
            return 1
        entry = append(data, args.lebensbuch, args.session_id, args.kompressionen, args.verification)
        save(args.file, data)
        print(f"OK: appended v{entry['version']} ({entry_hash(entry)})")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
