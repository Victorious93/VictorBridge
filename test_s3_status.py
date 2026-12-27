"""Host checks for the S3 firmware VB1 status line (VB-06).

Builds the firmware formatter (firmware/s3/components/vb_status/vb_format.c)
with the system C compiler and checks that every line it makes passes the
host validator in victorbridge.py. Skipped when no C compiler is installed.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

import victorbridge as vb

HERE = os.path.dirname(os.path.abspath(__file__))
COMP = os.path.join(HERE, "firmware", "s3", "components", "vb_status")
DUMP = os.path.join(HERE, "firmware", "s3", "test", "vb_format_dump.c")
CC = shutil.which("cc") or shutil.which("gcc")

USB = ["up", "down", "unknown"]
WIFI = ["up", "no_ip", "down", "unknown"]
NAT = ["on", "off", "unknown"]


@unittest.skipUnless(CC, "no C compiler")
class S3StatusFormatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.exe = os.path.join(cls.tmp.name, "vb_format_dump")
        subprocess.run([CC, "-std=c99", "-Wall", "-Wextra", "-Werror",
                        "-I", os.path.join(COMP, "include"),
                        os.path.join(COMP, "vb_format.c"), DUMP, "-o", cls.exe],
                       check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def dump(self, *args):
        return subprocess.run([self.exe, *args],
                              stdout=subprocess.PIPE).stdout

    def test_every_state_passes_validator(self):
        for usb in USB:
            for wifi in WIFI:
                for nat in NAT:
                    with self.subTest(usb=usb, wifi=wifi, nat=nat):
                        raw = self.dump(usb, wifi, nat)
                        self.assertTrue(raw.startswith(b"VB1 {"))
                        self.assertTrue(raw.endswith(b"\r\n"))
                        self.assertEqual(raw.count(b"\n"), 1)
                        line = raw[:-1]  # host keeps the CR, drops the LF
                        data = vb.parse_reply(line)
                        self.assertEqual(data["version"], 1)
                        self.assertEqual(data["board"], "esp32-s3")
                        self.assertEqual(data["links"], [
                            ["usb_ncm", usb, False],
                            ["wifi_sta", wifi, True],
                            ["nat", nat, None],
                        ])
                        self.assertLessEqual(len(line), 4096)

    def test_exact_line(self):
        self.assertEqual(
            self.dump("up", "no_ip", "on"),
            b'VB1 {"version":1,"board":"esp32-s3","platform":"esp-idf",'
            b'"links":[["usb_ncm","up",false],["wifi_sta","no_ip",true],'
            b'["nat","on",null]]}\r\n')

    def test_small_buffer_fails_cleanly(self):
        self.assertEqual(self.dump("up", "up", "on", "16"), b"ERROR\n")

    def test_capabilities_sees_wifi(self):
        data = vb.parse_reply(self.dump("down", "down", "on")[:-1])
        report = vb.capabilities(data)
        self.assertEqual(report["wireless_interfaces"], ["wifi_sta"])
        self.assertEqual(report["wireless_detection"], "detected")


class S3StatusSourceTests(unittest.TestCase):
    def read(self, *parts):
        with open(os.path.join(HERE, *parts)) as stream:
            return stream.read()

    def test_build_script_adds_component(self):
        script = self.read("build-s3.sh")
        self.assertIn("firmware/s3/components/vb_status", script)
        self.assertIn("vb_status", script)

    def test_firmware_does_not_print_secrets(self):
        for name in ("vb_status.c", "vb_format.c"):
            src = self.read("firmware", "s3", "components", "vb_status", name)
            for word in ("password", "ESP_LOG", "MACSTR", "IPSTR"):
                self.assertNotIn(word, src, name)


if __name__ == "__main__":
    unittest.main()
