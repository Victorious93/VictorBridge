"""Tests for tools/make_manifest.py using a sample flasher_args fixture."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(ROOT, "tools", "make_manifest.py")
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "flasher_args_sample")
COMMIT = "0123456789abcdef0123456789abcdef01234567"

sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_manifest  # noqa: E402


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.build = os.path.join(self.tmp, "build")
        shutil.copytree(FIXTURE, self.build)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def make(self):
        return make_manifest.build_manifest(self.build, "vb1-status-s3", COMMIT)

    def test_offsets_come_from_flasher_args_and_are_sorted(self):
        m = self.make()
        self.assertEqual([a["offset"] for a in m["artifacts"]], ["0x0", "0x8000", "0x10000"])
        self.assertEqual([a["file"] for a in m["artifacts"]], [
            "bootloader/bootloader.bin",
            "partition_table/partition-table.bin",
            "sample_app.bin",
        ])

    def test_sha256_and_size_match_files(self):
        import hashlib
        m = self.make()
        for a in m["artifacts"]:
            with open(os.path.join(self.build, a["file"]), "rb") as f:
                data = f.read()
            self.assertEqual(a["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(a["size"], len(data))

    def test_chip_settings_and_commit(self):
        m = self.make()
        self.assertEqual(m["format"], "victorbridge-manifest")
        self.assertEqual(m["version"], 1)
        self.assertEqual(m["project"], "vb1-status-s3")
        self.assertEqual(m["chip"], "esp32s3")
        self.assertEqual(m["source_commit"], COMMIT)
        self.assertEqual(m["flash_settings"], {"flash_mode": "dio", "flash_freq": "80m", "flash_size": "2MB"})
        self.assertEqual(make_manifest.check_manifest(m), [])

    def test_missing_bin_fails(self):
        os.remove(os.path.join(self.build, "sample_app.bin"))
        with self.assertRaises(ValueError):
            self.make()

    def test_path_escape_fails(self):
        p = os.path.join(self.build, "flasher_args.json")
        with open(p) as f:
            args = json.load(f)
        args["flash_files"]["0x10000"] = "../sample_app.bin"
        with open(p, "w") as f:
            json.dump(args, f)
        with self.assertRaises(ValueError):
            self.make()

    def test_check_rejects_bad_fields(self):
        m = self.make()
        m["artifacts"][0]["sha256"] = "ABC"
        m["artifacts"][1]["offset"] = "32768"
        m["source_commit"] = "not-a-commit"
        errors = make_manifest.check_manifest(m)
        self.assertTrue(any("sha256" in e for e in errors))
        self.assertTrue(any("offset" in e for e in errors))
        self.assertTrue(any("source_commit" in e for e in errors))

    def test_check_rejects_duplicate_offset(self):
        m = self.make()
        m["artifacts"][1]["offset"] = "0x0"
        self.assertTrue(any("twice" in e for e in make_manifest.check_manifest(m)))

    def test_command_line_writes_and_checks(self):
        out = os.path.join(self.tmp, "manifest.json")
        r = subprocess.run([sys.executable, TOOL, self.build, "--project", "vb1-status-s3",
                            "--commit", COMMIT, "--out", out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = subprocess.run([sys.executable, TOOL, "--check", out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Manifest check passed", r.stdout)


if __name__ == "__main__":
    unittest.main()
