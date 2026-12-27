# VictorBridge roadmap

## Active development

See the [contributor roadmap](docs/ROADMAP.md) for ownership, file boundaries and parallel tasks. Check [open PRs](https://github.com/Victorious93/VictorBridge/pulls) before starting work.

- Baseline on main at e547aa8 — Linux and MicroPython status, serial transport and experimental S3 build script.
- VB-01, Codex, branch `codex/vb1-capabilities` — host wireless detection and serial validation. Nine local tests passed. Board verification pending. [Find the PR and current merge state](https://github.com/Victorious93/VictorBridge/pulls?q=is%3Apr+head%3Acodex%2Fvb1-capabilities).
- VB-02 S3 build fix [#2](https://github.com/Victorious93/VictorBridge/pull/2) and VB-05 local provisioning design [#3](https://github.com/Victorious93/VictorBridge/pull/3) merged; [Linux and S3 main CI](https://github.com/Victorious93/VictorBridge/actions/runs/52130928205) passed. Provisioning implementation, Pi/Pico bench reports and S3 physical networking remain pending. No board has been certified.
- VB-06, Victorious, [#5](https://github.com/Victorious93/VictorBridge/pull/5) — S3 native firmware answers VB1 status. Built and CI-tested. Bench checks pending.
- VB-07 to VB-16 catalog plan added; VB-07 catalog layout done in CI ([#8](https://github.com/Victorious93/VictorBridge/pull/8), Victorious). The phone is the main controller, the PC is an optional helper, and other fleet repos stay separate and join as catalog entries or optional add-ons. See the [contributor roadmap](docs/ROADMAP.md).
- VB-17, Victorious, [#10](https://github.com/Victorious93/VictorBridge/pull/10) — VictorCloud catalog entry: Pi home cloud from the separate VictorCloud repo. Done in CI. Design only; nothing built or tested on hardware.
- VB-08, Victorious, [#11](https://github.com/Victorious93/VictorBridge/pull/11) — first catalog entries: MicroPython, VictorModem, pyra-claw, BakerPi, VictorLinux Pi edition and Raspberry Pi OS. Done in CI. Catalog data only; nothing flashed or tested on hardware.
- VB-09, Victorious, [#13](https://github.com/Victorious93/VictorBridge/pull/13) — CI firmware manifest with flash offsets and SHA-256 for the VB1 status S3 firmware. Done in CI. Built and CI-tested; not flashed on a board.
- VB-10, Victorious, [#14](https://github.com/Victorious93/VictorBridge/pull/14) — Android Manager design: catalog browser, board detection, flash plan, confirmations. Done (design) in CI. See [docs/android-manager.md](docs/android-manager.md). No app code; nothing tested on a phone or board.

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
