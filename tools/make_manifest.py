#!/usr/bin/env python3
"""Make a VictorBridge firmware manifest from an ESP-IDF build.

Reads flasher_args.json from a build folder and writes manifest.json that lists
each flashable .bin with its flash offset, size and SHA-256, plus the chip,
flash settings and source commit. See docs/manifest.md.

Usage:
  python3 tools/make_manifest.py BUILD_DIR --project vb1-status-s3 --commit SHA [--out manifest.json]
  python3 tools/make_manifest.py --check manifest.json
"""
import argparse
import hashlib
import json
import os
import re
import sys

FORMAT = "victorbridge-manifest"
VERSION = 1
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")
OFFSET_RE = re.compile(r"^0x[0-9a-f]+$")
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_rel(path):
    return isinstance(path, str) and path and not path.startswith("/") and ".." not in path.split("/")


def norm_offset(value):
    if isinstance(value, bool):
        raise ValueError(f"bad offset {value!r}")
    if isinstance(value, int):
        n = value
    elif isinstance(value, str):
        n = int(value, 16 if value.lower().startswith("0x") else 10)
    else:
        raise ValueError(f"bad offset {value!r}")
    if n < 0:
        raise ValueError(f"bad offset {value!r}")
    return "0x%x" % n


def build_manifest(build_dir, project, commit):
    args_path = os.path.join(build_dir, "flasher_args.json")
    with open(args_path, encoding="utf-8") as f:
        args = json.load(f)
    flash_files = args.get("flash_files")
    if not isinstance(flash_files, dict) or not flash_files:
        raise ValueError("flasher_args.json has no flash_files")
    extra = args.get("extra_esptool_args") or {}
    chip = extra.get("chip")
    if not isinstance(chip, str) or not chip:
        raise ValueError("flasher_args.json has no chip in extra_esptool_args")
    settings = args.get("flash_settings") or {}
    artifacts = []
    for off, rel in flash_files.items():
        if not safe_rel(rel):
            raise ValueError(f"unsafe flash file path {rel!r}")
        full = os.path.join(build_dir, rel)
        if not os.path.isfile(full):
            raise ValueError(f"flash file is missing: {rel}")
        artifacts.append({
            "file": rel,
            "offset": norm_offset(off),
            "size": os.path.getsize(full),
            "sha256": sha256_file(full),
        })
    artifacts.sort(key=lambda a: int(a["offset"], 16))
    return {
        "format": FORMAT,
        "version": VERSION,
        "project": project,
        "source_commit": commit.lower(),
        "chip": chip,
        "flash_settings": {
            "flash_mode": settings.get("flash_mode"),
            "flash_freq": settings.get("flash_freq"),
            "flash_size": settings.get("flash_size"),
        },
        "artifacts": artifacts,
    }


def check_manifest(m):
    errors = []
    if not isinstance(m, dict):
        return ["manifest must be a JSON object"]
    if m.get("format") != FORMAT:
        errors.append(f"'format' must be '{FORMAT}'")
    if m.get("version") != VERSION:
        errors.append(f"'version' must be {VERSION}")
    if not (isinstance(m.get("project"), str) and ID_RE.match(m.get("project", ""))):
        errors.append("'project' must be a catalog project id")
    if not (isinstance(m.get("source_commit"), str) and COMMIT_RE.match(m.get("source_commit", ""))):
        errors.append("'source_commit' must be a 7 to 40 character lowercase hex commit")
    if not (isinstance(m.get("chip"), str) and m.get("chip")):
        errors.append("'chip' must be a nonempty string")
    fs = m.get("flash_settings")
    if not isinstance(fs, dict):
        errors.append("'flash_settings' must be an object")
    else:
        for k in ("flash_mode", "flash_freq", "flash_size"):
            if k not in fs:
                errors.append(f"missing 'flash_settings.{k}'")
    arts = m.get("artifacts")
    if not isinstance(arts, list) or not arts:
        errors.append("'artifacts' must be a nonempty list")
        return errors
    seen = set()
    last = -1
    for i, a in enumerate(arts):
        w = f"artifacts[{i}]"
        if not isinstance(a, dict):
            errors.append(f"{w} must be an object")
            continue
        if not safe_rel(a.get("file")):
            errors.append(f"{w}.file must be a relative path without '..'")
        off = a.get("offset")
        if not (isinstance(off, str) and OFFSET_RE.match(off)):
            errors.append(f"{w}.offset must be a lowercase hex string like 0x10000")
        else:
            n = int(off, 16)
            if n in seen:
                errors.append(f"{w}.offset {off} is used twice")
            if n <= last:
                errors.append(f"{w}.offset {off} is not in ascending order")
            seen.add(n)
            last = n
        size = a.get("size")
        if not (isinstance(size, int) and not isinstance(size, bool) and size > 0):
            errors.append(f"{w}.size must be a positive integer")
        sha = a.get("sha256")
        if not (isinstance(sha, str) and SHA_RE.match(sha)):
            errors.append(f"{w}.sha256 must be 64 lowercase hex characters")
    return errors


def main(argv):
    p = argparse.ArgumentParser(description="Make or check a VictorBridge firmware manifest.")
    p.add_argument("path", help="ESP-IDF build folder, or manifest file with --check")
    p.add_argument("--project", help="catalog project id, for example vb1-status-s3")
    p.add_argument("--commit", help="source commit SHA")
    p.add_argument("--out", help="output file (default: BUILD_DIR/manifest.json)")
    p.add_argument("--check", action="store_true", help="check a manifest file instead of making one")
    a = p.parse_args(argv)
    if a.check:
        try:
            with open(a.path, encoding="utf-8") as f:
                m = json.load(f)
        except (OSError, ValueError) as e:
            print(f"Cannot read manifest: {e}")
            return 1
        errors = check_manifest(m)
        for e in errors:
            print(e)
        if errors:
            print(f"Manifest check failed: {len(errors)} error(s).")
            return 1
        print(f"Manifest check passed: {len(m['artifacts'])} artifact(s).")
        return 0
    if not a.project or not a.commit:
        print("--project and --commit are required")
        return 2
    try:
        m = build_manifest(a.path, a.project, a.commit)
    except (OSError, ValueError) as e:
        print(f"Cannot make manifest: {e}")
        return 1
    errors = check_manifest(m)
    if errors:
        for e in errors:
            print(e)
        return 1
    out = a.out or os.path.join(a.path, "manifest.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)
        f.write("\n")
    print(f"Wrote {out}: {len(m['artifacts'])} artifact(s), chip {m['chip']}.")
    for art in m["artifacts"]:
        print(f"  {art['offset']:>9}  {art['size']:>9}  {art['sha256']}  {art['file']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
