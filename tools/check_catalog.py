#!/usr/bin/env python3
"""Check the VictorBridge board catalog (VB-07).

Validates catalog/boards/*.json and catalog/projects/*.json using only the
Python standard library. Prints one line per problem and exits 1 if there
are any errors. Warnings do not fail the check.

Usage: python3 tools/check_catalog.py [CATALOG_DIR]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CATALOG = os.path.join(ROOT, "catalog")

FAMILIES = {"esp32", "rp2", "raspberry-pi"}
USB_VALUES = {"native usb", "usb-serial", "native usb or usb-serial"}
FLASH_METHODS = {"otg-serial", "uf2", "sd-image", "rpiboot", "ota", "pc-esptool"}
SETUP_CONTRACTS = {"vb1", "fleet-v1", "none"}
BUILD_PLACES = {"pc", "ci", "pc-or-ci", "phone", "none"}
STATUS_FLAGS = ("implemented", "built", "ci_tested", "physically_verified")

BOARD_REQUIRED = ("id", "name", "family", "chip", "usb", "flash_methods", "notes")
BOARD_OPTIONAL = ()
PROJECT_REQUIRED = ("id", "name", "source", "boards", "runtime", "build", "artifacts",
                    "flash_methods", "setup_contract", "status", "credentials_needed")
PROJECT_OPTIONAL = ("notes", "example")

ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
# Key names that suggest a secret value is stored in the catalog.
SECRET_KEY_RE = re.compile(
    r"passw|passwd|pwd|psk|token|secret|api_?key|private_?key|credential_value|"
    r"serial_?(number|no)|(^|_)mac(_|$)|mac_?address", re.I)
# Keys that may mention credentials but must only hold true or false.
BOOL_ONLY_KEYS = {"credentials_needed"}


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"{where}: warning: {msg}")


def load_json(path, where, rep):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        rep.error(where, f"cannot read JSON ({e.__class__.__name__})")
        return None


def check_secret_keys(obj, where, rep, path=""):
    """Walk the whole object and flag keys that look like secrets."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            here = f"{path}.{k}" if path else str(k)
            if k in BOOL_ONLY_KEYS:
                if not isinstance(v, bool):
                    rep.error(where, f"{here} must be true or false, never a value")
            elif SECRET_KEY_RE.search(str(k)):
                rep.error(where, f"key '{here}' looks like a secret or identifier; never store it in the catalog")
            check_secret_keys(v, where, rep, here)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            check_secret_keys(v, where, rep, f"{path}[{i}]")


def is_text(v):
    return isinstance(v, str) and v.strip() != ""


def check_keys(obj, required, optional, where, rep):
    for k in required:
        if k not in obj:
            rep.error(where, f"missing required field '{k}'")
    for k in obj:
        if k not in required and k not in optional:
            rep.warn(where, f"unknown field '{k}'")


def check_str_list(v, where, field, rep, allow_empty=True):
    if not isinstance(v, list) or not all(is_text(x) for x in v):
        rep.error(where, f"'{field}' must be a list of nonempty strings")
        return None
    if not allow_empty and not v:
        rep.error(where, f"'{field}' must not be empty")
        return None
    if len(set(v)) != len(v):
        rep.error(where, f"'{field}' has duplicate entries")
    return v


def check_board(obj, stem, where, rep):
    if not isinstance(obj, dict):
        rep.error(where, "board file must be a JSON object")
        return None
    check_secret_keys(obj, where, rep)
    check_keys(obj, BOARD_REQUIRED, BOARD_OPTIONAL, where, rep)
    bid = obj.get("id")
    if "id" in obj:
        if not is_text(bid) or not ID_RE.match(bid):
            rep.error(where, "'id' must be lowercase letters, digits and single dashes")
        elif bid != stem:
            rep.error(where, f"'id' ({bid}) must match the file name ({stem}.json)")
    if "name" in obj and not is_text(obj["name"]):
        rep.error(where, "'name' must be a nonempty string")
    if "family" in obj and obj["family"] not in FAMILIES:
        rep.error(where, f"'family' must be one of {sorted(FAMILIES)}")
    if "chip" in obj and obj["chip"] is not None and not is_text(obj["chip"]):
        rep.error(where, "'chip' must be a nonempty string or null")
    if "usb" in obj and obj["usb"] is not None and obj["usb"] not in USB_VALUES:
        rep.error(where, f"'usb' must be null or one of {sorted(USB_VALUES)}")
    if "notes" in obj and not isinstance(obj["notes"], str):
        rep.error(where, "'notes' must be a string")
    methods = None
    if "flash_methods" in obj:
        methods = check_str_list(obj["flash_methods"], where, "flash_methods", rep, allow_empty=False)
        if methods is not None:
            for m in methods:
                if m not in FLASH_METHODS:
                    rep.error(where, f"unknown flash method '{m}'")
    return {"id": bid, "methods": set(methods or [])}


def check_project(obj, stem, where, rep, boards):
    if not isinstance(obj, dict):
        rep.error(where, "project file must be a JSON object")
        return
    check_secret_keys(obj, where, rep)
    check_keys(obj, PROJECT_REQUIRED, PROJECT_OPTIONAL, where, rep)
    pid = obj.get("id")
    if "id" in obj:
        if not is_text(pid) or not ID_RE.match(pid):
            rep.error(where, "'id' must be lowercase letters, digits and single dashes")
        elif pid != stem:
            rep.error(where, f"'id' ({pid}) must match the file name ({stem}.json)")
    if "name" in obj and not is_text(obj["name"]):
        rep.error(where, "'name' must be a nonempty string")
    if "example" in obj and not isinstance(obj["example"], bool):
        rep.error(where, "'example' must be true or false")

    if "source" in obj:
        src = obj["source"]
        if not isinstance(src, dict):
            rep.error(where, "'source' must be an object with 'repo' and 'ref'")
        else:
            for k in ("repo", "ref"):
                if not is_text(src.get(k)):
                    rep.error(where, f"'source.{k}' must be a nonempty string")
            if is_text(src.get("repo")) and not REPO_RE.match(src["repo"]):
                rep.error(where, "'source.repo' must look like owner/name")
            for k in src:
                if k not in ("repo", "ref", "path"):
                    rep.warn(where, f"unknown field 'source.{k}'")

    board_methods = None
    if "boards" in obj:
        bl = check_str_list(obj["boards"], where, "boards", rep, allow_empty=False)
        if bl is not None:
            known = []
            for b in bl:
                if b not in boards:
                    rep.error(where, f"unknown board id '{b}'")
                else:
                    known.append(b)
            if known:
                board_methods = {b: boards[b]["methods"] for b in known}

    if "runtime" in obj and not is_text(obj["runtime"]):
        rep.error(where, "'runtime' must be a nonempty string")

    if "build" in obj:
        b = obj["build"]
        if not isinstance(b, dict):
            rep.error(where, "'build' must be an object with 'where' and 'steps'")
        else:
            if b.get("where") not in BUILD_PLACES:
                rep.error(where, f"'build.where' must be one of {sorted(BUILD_PLACES)}")
            if "steps" in b:
                check_str_list(b["steps"], where, "build.steps", rep)
            else:
                rep.error(where, "missing required field 'build.steps'")

    if "artifacts" in obj:
        arts = obj["artifacts"]
        if not isinstance(arts, list):
            rep.error(where, "'artifacts' must be a list")
        else:
            for i, a in enumerate(arts):
                aw = f"artifacts[{i}]"
                if not isinstance(a, dict):
                    rep.error(where, f"{aw} must be an object")
                    continue
                if not is_text(a.get("file")):
                    rep.error(where, f"{aw}.file must be a nonempty string")
                elif a["file"].startswith("/") or ".." in a["file"].split("/"):
                    rep.error(where, f"{aw}.file must be a relative path without '..'")
                off = a.get("offset")
                if off is not None and not ((isinstance(off, int) and not isinstance(off, bool) and off >= 0)
                                            or (isinstance(off, str) and re.match(r"^0x[0-9a-fA-F]+$", off))):
                    rep.error(where, f"{aw}.offset must be null, a nonnegative integer or a hex string like 0x10000")
                sha = a.get("sha256")
                if sha is not None and not (isinstance(sha, str) and SHA_RE.match(sha)):
                    rep.error(where, f"{aw}.sha256 must be null or 64 lowercase hex characters")
                if "size" in a:
                    size = a["size"]
                    if not (isinstance(size, int) and not isinstance(size, bool) and size > 0):
                        rep.error(where, f"{aw}.size must be a positive integer")
                for k in a:
                    if k not in ("file", "offset", "sha256", "size"):
                        rep.warn(where, f"unknown field '{aw}.{k}'")

    if "flash_methods" in obj:
        fm = check_str_list(obj["flash_methods"], where, "flash_methods", rep, allow_empty=False)
        if fm is not None:
            for m in fm:
                if m not in FLASH_METHODS:
                    rep.error(where, f"unknown flash method '{m}'")
                elif board_methods is not None:
                    for b, allowed in board_methods.items():
                        if m not in allowed:
                            rep.error(where, f"flash method '{m}' is not allowed on board '{b}'")

    if "setup_contract" in obj and obj["setup_contract"] not in SETUP_CONTRACTS:
        rep.error(where, f"'setup_contract' must be one of {sorted(SETUP_CONTRACTS)}")

    if "status" in obj:
        st = obj["status"]
        if not isinstance(st, dict):
            rep.error(where, "'status' must be an object")
        else:
            for k in STATUS_FLAGS:
                if k not in st:
                    rep.error(where, f"missing required field 'status.{k}'")
                elif not isinstance(st[k], bool):
                    rep.error(where, f"'status.{k}' must be true or false")
            if st.get("physically_verified") is True:
                note = st.get("bench_note")
                if not is_text(note):
                    rep.error(where, "'status.physically_verified' is true but there is no 'status.bench_note'")
            if "bench_note" in st and not isinstance(st["bench_note"], str):
                rep.error(where, "'status.bench_note' must be a string")

    if "credentials_needed" in obj and not isinstance(obj["credentials_needed"], bool):
        rep.error(where, "'credentials_needed' must be true or false, never a value")


def json_files(folder):
    if not os.path.isdir(folder):
        return None
    return sorted(f for f in os.listdir(folder) if f.endswith(".json"))


def check_catalog(catalog):
    rep = Report()
    boards = {}
    bdir = os.path.join(catalog, "boards")
    files = json_files(bdir)
    if files is None:
        rep.error("catalog/boards", "folder is missing")
        files = []
    elif not files:
        rep.error("catalog/boards", "no board files found")
    for fn in files:
        where = f"boards/{fn}"
        obj = load_json(os.path.join(bdir, fn), where, rep)
        if obj is None:
            continue
        info = check_board(obj, fn[:-5], where, rep)
        if info and is_text(info["id"]):
            if info["id"] in boards:
                rep.error(where, f"duplicate board id '{info['id']}'")
            boards[info["id"]] = info

    pdir = os.path.join(catalog, "projects")
    pfiles = json_files(pdir)
    if pfiles is None:
        rep.error("catalog/projects", "folder is missing")
        pfiles = []
    seen = set()
    for fn in pfiles:
        where = f"projects/{fn}"
        obj = load_json(os.path.join(pdir, fn), where, rep)
        if obj is None:
            continue
        check_project(obj, fn[:-5], where, rep, boards)
        if isinstance(obj, dict) and is_text(obj.get("id")):
            if obj["id"] in seen:
                rep.error(where, f"duplicate project id '{obj['id']}'")
            seen.add(obj["id"])
    return rep, len(files), len(pfiles)


def main(argv):
    catalog = argv[1] if len(argv) > 1 else DEFAULT_CATALOG
    if not os.path.isdir(catalog):
        print(f"catalog folder not found: {catalog}")
        return 1
    rep, nb, npj = check_catalog(catalog)
    for w in rep.warnings:
        print(w)
    for e in rep.errors:
        print(e)
    if rep.errors:
        print(f"Catalog check failed: {len(rep.errors)} error(s), {nb} board file(s), {npj} project file(s).")
        return 1
    print(f"Catalog check passed: {nb} board file(s), {npj} project file(s), {len(rep.warnings)} warning(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
