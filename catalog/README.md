# VictorBridge catalog

The catalog is the menu of boards and projects for VictorBridge. A controller, such as the phone app planned in VB-10, reads it to show which boards exist, which projects run on each board, and how each project is installed.

The phone is the main controller. The PC is an optional helper that can build firmware and hand it to the phone. Other fleet repos stay separate and join the catalog as entries or optional add-ons.

## Layout

```
catalog/
  README.md                 this file
  boards/<board-id>.json    one file per board model
  projects/<project-id>.json one file per project
  schema/project.schema.md  project entry fields
tools/check_catalog.py      checker, run in CI
test_catalog.py             tests for the checker
```

## Boards

Each board file is named after its `id`. Fields:

| Field | Meaning |
| --- | --- |
| `id` | Short id, same as the file name, for example `esp32-s3` |
| `name` | Display name |
| `family` | `esp32`, `rp2` (Pico) or `raspberry-pi` |
| `chip` | Chip or SoC name, or `null` if it depends on the model |
| `usb` | `native usb`, `usb-serial`, `native usb or usb-serial`, or `null` if not confirmed |
| `flash_methods` | Install methods this board allows (see below) |
| `notes` | Short plain notes |

Boards in the catalog now: ESP32, ESP32-S2, ESP32-S3, ESP32-C2, ESP32-C3, ESP32-C5, ESP32-C6, ESP32-H2, ESP32-P4, Pico, Pico W, Pico 2, Pico 2 W, Pi Zero, Pi Zero W, Pi Zero 2 W, Pi 3, Pi 4, Pi 5 and Compute Module 4.

A field is `null` when the value is not confirmed or depends on the exact model. Do not guess.

## Flash methods

| Method | What it means |
| --- | --- |
| `otg-serial` | Flash an ESP32 from a phone over a USB OTG cable, using the esptool serial protocol (planned in VB-11) |
| `pc-esptool` | Flash an ESP32 from a PC with esptool |
| `uf2` | Hold BOOTSEL, plug in the Pico, and copy a UF2 file to the drive it shows |
| `sd-image` | Write an operating system image to a microSD card, with a USB card reader or on a PC |
| `rpiboot` | Write a Compute Module with eMMC over USB using rpiboot |
| `ota` | Update a board that is already running, over the network (planned in VB-13) |

A project may only list flash methods that every board it supports allows.

## Projects

See [schema/project.schema.md](schema/project.schema.md). The first entry, [projects/vb1-status-s3.json](projects/vb1-status-s3.json), describes the VB1 status firmware for the ESP32-S3 from this repo. VB-08 adds MicroPython, VictorModem, Pyra Claw, BakerPi, the VictorLinux Pi edition and Raspberry Pi OS. VictorModem and Pyra Claw each have two entries, because a Pi hub and an ESP32 node use different install methods.

## How to add an entry

1. Pick a project id with lowercase letters, digits and dashes, for example `my-project`.
2. Create `catalog/projects/my-project.json` with every field in the schema.
3. List only board ids that exist in `catalog/boards/`.
4. List only flash methods that those boards allow.
5. Set the `status` flags honestly. Set `physically_verified` to `true` only after a bench test, and add a short `status.bench_note` that says what was tested. Never put serial numbers, MAC addresses or raw logs in the note.
6. Never put passwords, Wi-Fi keys, tokens or other secrets in a catalog file. `credentials_needed` is only `true` or `false`.
7. Run the checker and the tests:

```sh
python3 tools/check_catalog.py
python3 -m unittest -v
```

To add a new board model, create `catalog/boards/<board-id>.json` with the board fields above.

## Check

`python3 tools/check_catalog.py` checks every board and project file. It reports missing fields, unknown board ids, flash methods a board does not allow, keys that look like secrets, bad SHA-256 values, and `physically_verified: true` without a bench note. It exits with a nonzero code on errors. CI runs it in the Linux job.

## Pyra Claw hardware downloads

[Setup and first boot](https://github.com/Victorious93/pyra-claw/blob/030307a97f300f9e329bb969de7ae142b489076d/images/README.md) · [SHA256SUMS](https://github.com/Victorious93/pyra-claw/releases/download/hardware-030307a97f300f9e329bb969de7ae142b489076d/SHA256SUMS)

- [pyraclaw-pi5.img.xz](https://github.com/Victorious93/pyra-claw/releases/download/hardware-030307a97f300f9e329bb969de7ae142b489076d/pyraclaw-pi5.img.xz) — Pi 5 ARM64 Bookworm setup image. First boot requires network access and sudo pyraclaw-setup with your trusted private LAN CIDR.
- [pyraclaw-esp32dev.bin](https://github.com/Victorious93/pyra-claw/releases/download/hardware-030307a97f300f9e329bb969de7ae142b489076d/pyraclaw-esp32dev.bin) — Classic ESP32 Dev Module 4 MB only. Merged factory image overwrites NVS. Provision locally over USB. Do not use on S3 or C3.

Download both files with SHA256SUMS into an empty folder and run `sha256sum -c SHA256SUMS`. Stop on a mismatch. Verify the destination and back up before flashing. Neither target is bench verified.

### Checking or updating the pair

Run `python3 tools/pyra_release.py` from the repository root to stream both files and check SHA256SUMS and any pinned hashes and sizes. Allow about 540 MB of traffic. No hardware is accessed. CI runs this check on pull requests that change these entries.

For a new hardware release, run `python3 tools/pyra_release.py --update COMMIT` with the full Pyra Claw release commit. Both downloads must pass before any catalog edits. Review board compatibility and the upstream build results, update the CI status after verification, run `python3 tools/check_catalog.py`, and review the changes before merging. A matching digest cannot confirm hardware operation.
