# VictorBridge contributor roadmap

[Board matrix and milestones](../ROADMAP.md) · [Open pull requests](https://github.com/Victorious93/VictorBridge/pulls)

## Coordination

Use the live PR list to confirm ownership. Before editing a shared file, check active branches and open a draft PR naming the task, owner and files. Update this table in the same change. After merge, keep physical verification separate from implementation status. Never commit real credentials, serial numbers or raw provisioning logs.

| ID | Owner or availability at planning time | Scope and files | Completion evidence |
| --- | --- | --- | --- |
| VB-01 | Done · Codex · [#1](https://github.com/Victorious93/VictorBridge/pull/1) | victorbridge.py, test_capabilities.py, README and roadmaps | Merged to main at 6339304. Nine local tests passed. Run both commands against real boards next |
| VB-02 | Done · Victorious · [#2](https://github.com/Victorious93/VictorBridge/pull/2) | build-s3.sh and CI workflow | ESP-IDF S3 build passed on [main CI](https://github.com/Victorious93/VictorBridge/actions/runs/52130928205); USB networking and NAT remain bench checks |
| VB-03 | Open | docs/bench/pi.md | Capture Pi Zero v1.3 with and without adapter, Zero 2 W, Pi 4 and 5. Compare with kernel inventory |
| VB-04 | Open | docs/bench/mcu.md | Compare Pico and Pico 2 with W variants and ESP32 family. Record console type, reset and reconnect |
| VB-05 | Done (design) · Victorious · [#3](https://github.com/Victorious93/VictorBridge/pull/3) | docs/provisioning.md | [Local provisioning design](provisioning.md) merged; implementation and physical verification pending |
| VB-06 | Done (built, CI) · Victorious · [#5](https://github.com/Victorious93/VictorBridge/pull/5) | firmware/s3/ (VB1 status component), build-s3.sh, host tests, docs/ROADMAP.md | S3 firmware answers VB1 status; Linux tests and S3 build passed in CI. Bench checks pending: DHCP, DNS, reconnect, secret-free logging and a real serial status run |
| VB-07 | Done (CI) · Victorious · [#8](https://github.com/Victorious93/VictorBridge/pull/8) | catalog/ (boards, schema, projects), tools/check_catalog.py, tests, CI workflow, docs/ROADMAP.md | Catalog layout: a folder per ESP32 and Pi/Pico board model, project entry schema, checker in CI. 20 board files and one project entry (VB1 status on ESP32-S3); checker and 41 Linux tests passed in CI. No hardware involved |
| VB-08 | Done (CI) · Victorious · [#11](https://github.com/Victorious93/VictorBridge/pull/11) | catalog/projects/ | First catalog entries: VB1 status firmware, MicroPython, VictorModem, pyra-claw, BakerPi, VictorLinux Pi edition, Raspberry Pi OS. Added 9 entries: micropython-esp32, micropython-pico, victormodem-esp32, victormodem-pi5-hub, pyra-claw-pi5-hub, pyra-claw-esp32-wake, bakerpi-installer-pi-zero, victorlinux-pi, raspberry-pi-os. Catalog check and Linux tests passed in CI. No hardware involved |
| VB-09 | Done (CI) · Victorious · [#13](https://github.com/Victorious93/VictorBridge/pull/13) | build scripts, catalog/projects/ | Firmware builds on PC/CI that output files, flash offsets and SHA-256 per entry. The S3 CI job writes manifest.json from flasher_args.json and uploads it with the bootloader, partition table and app .bin files as the Actions artifact vb1-status-s3-firmware. Manifest tests, catalog check and S3 build passed in CI. Not flashed on a board |
| VB-10 | Done (design, CI) · Victorious · [#14](https://github.com/Victorious93/VictorBridge/pull/14) | docs/ (Android Manager design) | Android Manager design: catalog browser, board detection, flash plan, confirmations. [Design](android-manager.md) merged; design only, no app code, nothing tested on a phone or board. Decisions on the five open questions recorded (owner, Dec 27, 2026) in [#15](https://github.com/Victorious93/VictorBridge/pull/15) |
| VB-11 | Open | Android Manager (later) | Android USB-serial drivers and esptool-protocol flashing over OTG for the ESP32 family |
| VB-12 | Open | Android Manager (later) | Pico UF2 copy and Pi SD-card writing from the phone; rpiboot later |
| VB-13 | Open | firmware, host tools (later) | OTA updates: ESP32 two-slot signed updates, Pi updates over SSH, with pairing |
| VB-14 | Open | PC helper (later) | PC helper that builds, stores and serves catalog firmware to the phone. Optional link to the separate repo [Victorious93/victorious-flash](https://github.com/Victorious93/victorious-flash) for writing Raspberry Pi SD cards; victorious-flash can read the catalog to offer Pi images. A link, not a merge |
| VB-15 | Open | optional AI tool layer (later) | Optional AI tool layer, read-only tools first; any flash needs owner confirmation |
| VB-16 | Open | catalog/projects/ | Outdoor Wi-Fi reach recipe (Pi or ESP32 repeater) as a catalog entry |
| VB-17 | Done (CI) · Victorious · [#10](https://github.com/Victorious93/VictorBridge/pull/10) | catalog/projects/victorcloud-pi.json, docs/ROADMAP.md, ROADMAP.md, README.md | VictorCloud catalog entry: Pi home cloud from the separate VictorCloud repo |

Catalog plan (VB-07 to VB-16): the phone is the main controller. The PC is an optional helper. Other fleet repos stay separate and join as catalog entries or optional add-ons.

## Shared contract

VB-01 adds a host command only. Continue sending `VB1 status` and returning a single VB1-prefixed JSON line with integer version 1 and a links array. Each link has a nonempty name, state string and true, false or null wireless flag. Maximum serial line length is 4096 bytes before LF, including prefix and optional CR. Preserve optional board, platform and warning fields. No new firmware command is required.

Use `python3 -m unittest -v` for host changes. For hardware tests record revision, runtime, command, expected and actual results, and whether the check survived a cold boot. Note untested boards explicitly.
