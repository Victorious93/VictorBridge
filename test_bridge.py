import os
import pty
import threading
import unittest
from unittest.mock import patch, Mock
import victorbridge as vb


class BridgeTests(unittest.TestCase):
    def test_local(self):
        self.assertEqual(vb.status()["version"], 1)

    def test_pico(self):
        with patch.object(vb, "MICRO", True), patch.object(vb, "radio", return_value=None):
            self.assertEqual(vb.status()["links"], [])

    def test_wireless(self):
        nic = Mock()
        nic.isconnected.return_value = True
        with patch.object(vb, "MICRO", True), patch.object(vb, "radio", return_value=nic):
            self.assertEqual(vb.status()["links"], [["wlan", "up", True]])

    def test_serial(self):
        master, slave = pty.openpty()
        def device():
            if os.read(master, 128).strip() == b"VB1 status":
                os.write(master, b'boot\r\nVB1 status\r\nVB1 {"version":1,"links":[]}\r\n')
        thread = threading.Thread(target=device, daemon=True)
        thread.start()
        try:
            self.assertEqual(vb.remote(os.ttyname(slave), 2)["links"], [])
            thread.join(1)
            with self.assertRaises(TimeoutError):
                vb.remote(os.ttyname(slave), 0.1)
        finally:
            os.close(slave)
            os.close(master)

    def test_pi_with_usb_wifi(self):
        with patch.object(os, "listdir", return_value=["lo", "wlan0"]), \
                patch.object(os.path, "isdir", return_value=True), \
                patch.object(os.path, "exists", side_effect=lambda p: p.endswith("/wireless")), \
                patch.object(vb, "read", side_effect=["Pi Zero", "down"]):
            self.assertEqual(vb.status()["links"], [["wlan0", "down", True]])
