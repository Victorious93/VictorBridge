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
