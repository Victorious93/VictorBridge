"""Tests for the catalog checker (VB-07)."""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tools"))

import check_catalog as cc  # noqa: E402

CATALOG = os.path.join(HERE, "catalog")

EXPECTED_BOARDS = {
    "esp32", "esp32-s2", "esp32-s3", "esp32-c2", "esp32-c3", "esp32-c5", "esp32-c6",
    "esp32-h2", "esp32-p4", "rp2040-pico", "rp2040-pico-w", "rp2350-pico2",
    "rp2350-pico2-w", "pi-zero", "pi-zero-w", "pi-zero-2-w", "pi-3", "pi-4", "pi-5", "cm4",
}


class CatalogCopy(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cat = os.path.join(self.tmp.name, "catalog")
        shutil.copytree(CATALOG, self.cat)

    def tearDown(self):
        self.tmp.cleanup()

    def path(self, *parts):
        return os.path.join(self.cat, *parts)

    def load(self, *parts):
        with open(self.path(*parts), encoding="utf-8") as f:
            return json.load(f)

    def save(self, obj, *parts):
        with open(self.path(*parts), "w", encoding="utf-8") as f:
            json.dump(obj, f)

    def errors(self):
        rep, _, _ = cc.check_catalog(self.cat)
        return rep.errors

    def assertError(self, text):
        errs = self.errors()
        self.assertTrue(any(text in e for e in errs), f"{text!r} not in {errs}")


class RealCatalogTests(CatalogCopy):
    def test_repo_catalog_passes(self):
        rep, nb, npj = cc.check_catalog(CATALOG)
        self.assertEqual(rep.errors, [])
        self.assertEqual(nb, 20)
        self.assertGreaterEqual(npj, 1)

    def test_all_expected_boards_present(self):
        ids = {f[:-5] for f in os.listdir(os.path.join(CATALOG, "boards")) if f.endswith(".json")}
        self.assertEqual(ids, EXPECTED_BOARDS)

    def test_command_exit_codes(self):
        script = os.path.join(HERE, "tools", "check_catalog.py")
        ok = subprocess.run([sys.executable, script], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn("passed", ok.stdout)
        os.remove(self.path("boards", "esp32-s3.json"))
        bad = subprocess.run([sys.executable, script, self.cat], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("unknown board id 'esp32-s3'", bad.stdout)


class BoardTests(CatalogCopy):
    def test_missing_field(self):
        b = self.load("boards", "pi-4.json")
        del b["family"]
        self.save(b, "boards", "pi-4.json")
        self.assertError("missing required field 'family'")

    def test_bad_family(self):
        b = self.load("boards", "pi-4.json")
        b["family"] = "toaster"
        self.save(b, "boards", "pi-4.json")
        self.assertError("'family' must be one of")

    def test_id_must_match_file_name(self):
        b = self.load("boards", "pi-5.json")
        b["id"] = "pi-four"
        self.save(b, "boards", "pi-5.json")
        self.assertError("must match the file name")

    def test_unknown_board_flash_method(self):
        b = self.load("boards", "rp2040-pico.json")
        b["flash_methods"] = ["uf2", "laser"]
        self.save(b, "boards", "rp2040-pico.json")
        self.assertError("unknown flash method 'laser'")

    def test_bad_usb_value(self):
        b = self.load("boards", "esp32.json")
        b["usb"] = "firewire"
        self.save(b, "boards", "esp32.json")
        self.assertError("'usb' must be null")

    def test_null_chip_and_usb_allowed(self):
        b = self.load("boards", "pi-3.json")
        self.assertIsNone(b["chip"])
        self.assertEqual(self.errors(), [])

    def test_broken_json(self):
        with open(self.path("boards", "cm4.json"), "w") as f:
            f.write("{not json")
        self.assertError("cannot read JSON")


class ProjectTests(CatalogCopy):
    P = ("projects", "vb1-status-s3.json")

    def edit(self, fn):
        p = self.load(*self.P)
        fn(p)
        self.save(p, *self.P)

    def test_missing_field(self):
        self.edit(lambda p: p.pop("setup_contract"))
        self.assertError("missing required field 'setup_contract'")

    def test_unknown_board(self):
        self.edit(lambda p: p.__setitem__("boards", ["esp32-s9"]))
        self.assertError("unknown board id 'esp32-s9'")

    def test_flash_method_not_allowed_on_board(self):
        self.edit(lambda p: p.__setitem__("flash_methods", ["uf2"]))
        self.assertError("flash method 'uf2' is not allowed on board 'esp32-s3'")

    def test_pico_cannot_use_esptool(self):
        def fn(p):
            p["boards"] = ["rp2040-pico-w"]
            p["flash_methods"] = ["pc-esptool"]
        self.edit(fn)
        self.assertError("not allowed on board 'rp2040-pico-w'")

    def test_secret_keys_rejected(self):
        for key in ("password", "wifi_psk", "api_token", "private_key", "secret"):
            with self.subTest(key=key):
                p = self.load(*self.P)
                p["build"][key] = "x"
                self.save(p, *self.P)
                self.assertError("looks like a secret")
                self.save(self.load(*(("projects", "vb1-status-s3.json"))), *self.P)

    def test_nested_secret_key_rejected(self):
        self.edit(lambda p: p["source"].__setitem__("Password", "x"))
        self.assertError("looks like a secret")

    def test_credentials_needed_must_be_bool(self):
        self.edit(lambda p: p.__setitem__("credentials_needed", "hunter2"))
        self.assertError("'credentials_needed' must be true or false")

    def test_sha256_format(self):
        self.edit(lambda p: p.__setitem__("artifacts", [{"file": "app.bin", "offset": "0x10000", "sha256": "ABC"}]))
        self.assertError("sha256 must be null or 64 lowercase hex")

    def test_valid_artifact(self):
        self.edit(lambda p: p.__setitem__("artifacts", [
            {"file": "bootloader.bin", "offset": 0, "sha256": "a" * 64},
            {"file": "app.bin", "offset": "0x10000", "sha256": None}]))
        self.assertEqual(self.errors(), [])

    def test_artifact_path_escape(self):
        self.edit(lambda p: p.__setitem__("artifacts", [{"file": "../app.bin", "offset": None, "sha256": None}]))
        self.assertError("relative path")

    def test_physically_verified_needs_bench_note(self):
        self.edit(lambda p: p["status"].__setitem__("physically_verified", True))
        self.assertError("no 'status.bench_note'")

    def test_physically_verified_with_bench_note(self):
        def fn(p):
            p["status"]["physically_verified"] = True
            p["status"]["bench_note"] = "Bench test on one board, status reply checked."
        self.edit(fn)
        self.assertEqual(self.errors(), [])

    def test_status_flag_must_be_bool(self):
        self.edit(lambda p: p["status"].__setitem__("built", "yes"))
        self.assertError("'status.built' must be true or false")

    def test_bad_setup_contract(self):
        self.edit(lambda p: p.__setitem__("setup_contract", "other"))
        self.assertError("'setup_contract' must be one of")

    def test_bad_source_repo(self):
        self.edit(lambda p: p["source"].__setitem__("repo", "https://example.com/x"))
        self.assertError("'source.repo' must look like owner/name")

    def test_duplicate_project_id(self):
        p = self.load(*self.P)
        self.save(p, "projects", "copy.json")
        self.assertError("must match the file name")


if __name__ == "__main__":
    unittest.main()
