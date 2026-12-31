import contextlib
import hashlib
import io
import unittest
from tools import pyra_release as pyra


class ReleaseTests(unittest.TestCase):
    def test_pair(self):
        pyra.read_pair(pyra.ROOT)

    def test_checksums(self):
        lines = ["a"*64 + "  " + target[1] for target in pyra.TARGETS.values()]
        self.assertEqual(len(pyra.checksums("\n".join(lines))), 2)
        for invalid in [lines[:1], lines + lines, ["bad"], lines + ["a"*64 + "  other"]]:
            with self.assertRaises(ValueError):
                pyra.checksums("\n".join(invalid))

    def test_stream(self):
        good = hashlib.sha256(b"ok").hexdigest()
        self.assertEqual(pyra.measure(io.BytesIO(b"ok"), 2, good), 2)
        for bad in [b"", b"no", b"toolong"]:
            with self.assertRaises(ValueError):
                pyra.measure(io.BytesIO(bad), 2, good)

    def test_update_requires_both_downloads(self):
        import json
        from pathlib import Path
        import tempfile

        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = Path(tmp)
            (root / "projects").mkdir()
            paths = [Path("README.md")] + [Path("projects", k + ".json") for k in pyra.TARGETS]
            for path in paths:
                (root / path).write_bytes((pyra.ROOT / path).read_bytes())
            names = [t[1] for t in pyra.TARGETS.values()]
            data = {name: name.encode() for name in names}
            data["SHA256SUMS"] = "".join(
                hashlib.sha256(data[name]).hexdigest() + "  " + name + "\n" for name in names
            ).encode()

            def fetch(url, timeout):
                return io.BytesIO(data[url.rsplit("/", 1)[1]])

            ref = "b" * 40
            data[names[-1]] = b"broken"
            with self.assertRaises(ValueError):
                pyra.verify(root, ref, fetch)
            for path in paths:
                self.assertEqual((root / path).read_bytes(), (pyra.ROOT / path).read_bytes())
            data[names[-1]] = names[-1].encode()
            pyra.verify(root, ref, fetch)
            self.assertEqual(pyra.read_pair(root)[0], ref)
            self.assertIn(ref, (root / "README.md").read_text())
            for path in paths[1:]:
                item = json.loads((root / path).read_text())
                self.assertFalse(item["status"]["physically_verified"])
                self.assertTrue(item["artifacts"][0]["sha256"])
