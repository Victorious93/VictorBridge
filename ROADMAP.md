# VictorBridge roadmap

## First milestone — shared status

All entries are targets awaiting board validation. Keep one protocol across runtimes and select features by detected interfaces.

| Target | First runtime | Bench check |
| --- | --- | --- |
| ESP32 classic, C3, C6 | MicroPython | Serial status via board console, connected and disconnected |
| ESP32-S2, S3 | MicroPython | Serial status first, separate native USB networking trial starting on S3 |
| Pi Zero v1.3 | Raspberry Pi OS Lite 32-bit | Compare offline inventory with a supported USB Wi-Fi adapter attached through OTG |
| Pi Zero W, Zero 2 W | Raspberry Pi OS | Verify onboard wireless state changes |
| Pi 4, Pi 5 | Raspberry Pi OS | Identify Ethernet and Wi-Fi independently |
| Pico, Pico 2 (RP2040 / RP2350) | MicroPython | Serial-only status with no onboard radio |
| Pico W, Pico 2 W | MicroPython | Verify WLAN detection and reconnect |

Record exact board revision, runtime version, port, observed output and reset behavior. Repeat after cold boot. Do not mark support based on compilation alone.

## Next milestones

1. Add local provisioning with no credential echo, a forget action and bounded reconnects. Verify that secrets never appear in logs. Port VB1 status to the S3 native firmware.
2. Test USB enumeration, DHCP, DNS, outbound traffic, unplug recovery and throughput on Ubuntu. Repeat on S2 before enabling that profile. Use a Linux routing backend on Pi computers. Do not assume every USB port supports gadget mode.
3. Add capability discovery for BLE, ESP-NOW and external radios. Require explicit pairing before control. Keep unsupported features hidden.
4. Build the local dashboard, Android Manager, SDK and opt-in Droidcommand-AI and VictorLinux integrations.
5. Prototype Mini, Cable and Pro hardware. Validate power isolation, current limits and USB-C roles before charging passthrough.
