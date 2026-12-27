import unittest
from unittest.mock import patch
import io
import json
import victorbridge as vb


class CapabilitiesTests(unittest.TestCase):
    def test_detection(self):
        for links, expected in [
            ([], "not_detected"),
            ([["eth0", "up", False]], "not_detected"),
            ([["usb0", "unknown", None]], "unknown"),
            ([["eth0", "up", False], ["wlan0", "down", True]], "detected"),
        ]:
            with self.subTest(links=links):
                report = vb.capabilities({"links": links})
                self.assertEqual(report["wireless_detection"], expected)

    def test_missing_inventory(self):
        report = vb.capabilities({"warning": "blocked", "links": []})
        self.assertEqual(report["wireless_detection"], "unknown")
        self.assertEqual(report["warning"], "blocked")

    def test_serial_cli_reuses_status(self):
        packet = {"version": 1, "board": "test", "links": [["wlan", "down", True]]}
        with patch("sys.argv", ["vb", "capabilities", "--serial", "port"]), \
                patch.object(vb, "remote", return_value=packet) as remote, \
                patch("sys.stdout", new_callable=io.StringIO) as output:
            vb.main()
            remote.assert_called_once_with("port")
            self.assertEqual(json.loads(output.getvalue())["wireless_interfaces"], ["wlan"])

    def test_invalid_replies(self):
        for line in [b"VB1 {", b"VB1 {" + b" " * 4096 + b"}",
                     b'VB1 {"version":true,"links":[]}',
                     b'VB1 {"version":1,"links":[["x"]]}',
                     b'VB1 {"version":1,"links":[["x","up",1]]}']:
            with self.subTest(line=line[:40]), self.assertRaises(ValueError):
                vb.parse_reply(line)
