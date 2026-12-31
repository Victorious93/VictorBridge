"""Verify a matched Pyra Claw release. Never write to hardware."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1] / "catalog"
REPO = "Victorious93/pyra-claw"
TARGETS = {
    "pyra-claw-esp32-wake": ("esp32", "pyraclaw-esp32dev.bin", "0x0", 4 << 20),
    "pyra-claw-pi5-hub": ("pi-5", "pyraclaw-pi5.img.xz", None, 2 << 30),
}


def read_pair(root):
    entries = {}
    refs = set()
    for key, (board, name, offset, _) in TARGETS.items():
        item = json.loads((root / "projects" / (key + ".json")).read_text())
        artifact, = item["artifacts"]
        ref = item["source"]["ref"]
        if (item["id"] != key or item["source"]["repo"] != REPO
                or item["boards"] != [board] or artifact["file"] != name
                or artifact["offset"] != offset or not re.fullmatch("[0-9a-f]{40}", ref)):
            raise ValueError("Unexpected board, file, offset or source for " + key)
        refs.add(ref)
        entries[key] = item
    if len(refs) != 1:
        raise ValueError("Mixed Pyra Claw releases")
    return refs.pop(), entries


def checksums(text):
    result = {}
    for line in text.splitlines():
        match = re.fullmatch(r"([a-f0-9]{64})  ([a-z0-9.-]+)", line)
        if not match or match[2] in result:
            raise ValueError("Malformed or duplicate checksum")
        result[match[2]] = match[1]
    if set(result) != {t[1] for t in TARGETS.values()}:
        raise ValueError("Expected both hardware images")
    return result


def measure(stream, limit, expected):
    digest = hashlib.sha256()
    size = 0
    while True:
        block = stream.read(1024 * 1024)
        if not block:
            break
        size += len(block)
        if size > limit:
            raise ValueError("Oversized asset")
        digest.update(block)
    if not size or digest.hexdigest() != expected:
        raise ValueError("Empty asset or checksum mismatch")
    return size


def verify(root, update=None, opener=urlopen):
    old, entries = read_pair(root)
    ref = update or old
    if not re.fullmatch("[0-9a-f]{40}", ref):
        raise ValueError("Expected a full lowercase commit SHA")
    guide = (root / "README.md").read_text()
    base = f"https://github.com/{REPO}/releases/download/hardware-"
    for name in ["SHA256SUMS", *(t[1] for t in TARGETS.values())]:
        if base + old + "/" + name not in guide:
            raise ValueError("Missing release link for " + name)
    url = base + ref + "/"
    with opener(url + "SHA256SUMS", timeout=60) as response:
        sums = checksums(response.read(4096).decode("ascii"))
    for key, item in entries.items():
        _, name, _, limit = TARGETS[key]
        if base + old + "/" + name not in item["notes"]:
            raise ValueError("Stale catalog link for " + name)
        with opener(url + name, timeout=120) as response:
            size = measure(response, limit, sums[name])
        artifact = item["artifacts"][0]
        if ref == old:
            if artifact["sha256"] not in (None, sums[name]) or artifact.get("size") not in (None, size):
                raise ValueError("Published asset changed for " + name)
        if update and ref != old:
            item["status"]["physically_verified"] = False
            item["status"].pop("bench_note", None)
            item["status"]["ci_tested"] = False
        artifact.update(size=size, sha256=sums[name])
        item["source"]["ref"] = ref
        item["notes"] = item["notes"].replace(old, ref)
        print(name, size, sums[name])
    if update:
        for key, item in entries.items():
            (root / "projects" / (key + ".json")).write_text(json.dumps(item, indent=2) + "\n")
        (root / "README.md").write_text(guide.replace(old, ref))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", metavar="COMMIT", help="Refresh both entries after verification")
    verify(ROOT, parser.parse_args().update)
