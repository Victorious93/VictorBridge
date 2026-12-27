# VictorBridge Android Manager design (VB-10)

Status: design only. No app code exists yet. The five open questions were decided on Dec 27, 2026 (see section 16). Nothing here is built or tested on a phone or board. [Certain]

Later tasks depend on this design: VB-11 (ESP32 flashing over OTG), VB-12 (Pico UF2 and Pi SD cards), VB-13 (OTA updates), VB-14 (PC helper), VB-15 (optional AI layer) and VB-16 (outdoor Wi-Fi recipe as a catalog entry).

## 1. The idea

The phone is the controller.

1. You plug a board into the phone with a USB OTG cable.
2. The app works out which board it is.
3. The app shows the catalog projects that fit that board. Projects that do not fit are hidden.
4. You pick one, tap **Flash**, and confirm.
5. The app writes the firmware, checks it, and shows the result.
6. Later, a board that already runs VictorBridge firmware can be updated over Wi-Fi, with no cable.

The PC is an optional helper. It builds big firmware, keeps firmware files with checksums, and writes Raspberry Pi SD cards. The phone works without it.

## 2. Goals and non-goals

Goals:

- Show which board is plugged in and what it can run.
- Flash ESP32 boards over OTG, and copy UF2 files to Picos.
- Help with Raspberry Pi SD cards, on the phone with a USB card reader or with the PC helper.
- Set up Wi-Fi on a board using the VB-05 local provisioning rules.
- Update boards over Wi-Fi later (VB-13).
- Work offline with a bundled catalog.
- Never flash without a clear confirm from the owner.

Non-goals:

- No automatic flashing when a board is plugged in.
- No cloud account and no telemetry.
- No merging of other fleet repos. They stay separate and appear only as catalog entries or optional add-ons.
- No change to the VB1 wire contract.
- No AI decision that flashes a board. Any flash needs the owner's confirm.
- No cellular or 5G features.

## 3. Screens

### 3.1 Home / Devices

- Lists boards plugged in over USB, and later boards paired over Wi-Fi.
- Each board shows a name, the detected model or "unknown", and the connection type (USB or Wi-Fi).
- A button opens the catalog without a board, to browse.
- Empty state: "Plug in a board with an OTG cable."

### 3.2 Board detail (VB1 status)

- Shows what the app knows: USB vendor and product id, chip found from the ROM bootloader, and the board model if known.
- If the board runs VictorBridge firmware, the app sends `VB1 status` at 115200 baud and shows the reply: board, platform, and each link with its state and wireless flag.
- The reply is one line, `VB1 ` plus JSON, version 1, at most 4096 bytes. The app rejects longer or broken replies and shows "status not available".
- Status never shows Wi-Fi passwords. The app does not store serial numbers or MAC addresses.
- Actions: **Pick a tool**, **Provision**, **Updates**.

### 3.3 Catalog / Pick a tool

- Shows projects from `catalog/projects/` whose `boards` list includes the detected board.
- Each project shows its name, runtime, install method, and status flags (implemented, built, CI-tested, physically verified), shown separately.
- A project that is not physically verified shows "Not tested on hardware yet".
- Shows where the firmware comes from (repo and commit) and whether setup needs credentials.

### 3.4 Flash confirm, progress and verify

- Before writing, the app shows: board, project, firmware source and commit, each file with its offset, size and SHA-256 from the VB-09 manifest, and whether the flash will be erased.
- Before writing, the app offers a backup of the current flash. The owner can make the backup or skip it.
- Normal flashing writes only the files listed in the manifest. A full chip erase is a separate action, behind an extra warning and its own confirm.
- The owner must tap **Confirm flash**. There is no default "yes".
- Progress shows per file: download or copy, check, write, verify.
- After writing, the app verifies (see section 7) and shows pass or fail in plain words.
- If anything fails, the app stops and explains what to do next. It never retries a flash on its own.

### 3.5 Provision (VB-05)

- Follows [the local provisioning design](provisioning.md).
- Asks for the physical presence step on the board, then opens the short configuration window.
- Wi-Fi name and password are typed on the phone. The password field is hidden and never shown again.
- Offers **Forget** to remove stored Wi-Fi details, with the same presence step.
- Note: VB-05 adds no firmware command yet. This screen is planned, not built.

### 3.6 Updates / OTA (VB-13)

- For boards already running VictorBridge firmware and paired with the phone.
- Shows the installed version and the available version.
- ESP32: two-slot signed updates. Pi: updates over SSH.
- Every update needs pairing and a confirm. Unsigned or badly signed updates are refused.

### 3.7 PC helper link (VB-14)

- Optional. The phone can connect to the PC helper on the home network to get firmware files the phone cannot build.
- Shows files with their SHA-256, and checks them before use.
- Can point to [victorious-flash](https://github.com/Victorious93/victorious-flash) on the PC for writing Raspberry Pi SD cards. This is a link, not a merge.
- If no PC helper is set up, the app still works with bundled and downloaded files.

### 3.8 Settings

- Catalog source: bundled snapshot by default. The optional GitHub catalog fetch is off by default, and the owner can turn it on here.
- PC helper address (optional).
- Theme: dark neon only.
- Clear saved Wi-Fi details.
- About: app version, catalog commit, licenses.

### 3.9 Flow

```mermaid
flowchart TD
  A[Plug board into phone over OTG] --> B{Detect board}
  B -->|ESP32 chip found| C[Board detail]
  B -->|Pico in BOOTSEL| C
  B -->|Unknown| U[Show what was found and let owner pick the model]
  U --> C
  C -->|VB1 status if supported| C
  C --> D[Catalog: projects that fit this board]
  D --> E[Flash confirm: files, offsets, SHA-256, erase warning]
  E -->|Owner confirms| F[Write firmware]
  E -->|Cancel| D
  F --> G{Verify}
  G -->|Pass| H[Done: offer Provision]
  G -->|Fail| I[Stop and explain. No automatic retry]
  H --> J[Later: Updates over Wi-Fi with pairing and confirm]
```

## 4. Board detection

Detection uses several hints, from weak to strong. The app shows how sure it is.

| Step | What it uses | What it tells | Strength |
| --- | --- | --- | --- |
| 1 | USB vendor id and product id (VID/PID) | The kind of USB chip | Hint only |
| 2 | ESP chip id from the ROM bootloader | The ESP32 family chip | Strong for ESP32 |
| 3 | Pico BOOTSEL mass storage | A Pico in bootloader mode | Strong for Pico family |
| 4 | `VB1 status` reply | Board and platform reported by VictorBridge firmware | Strong, only if that firmware is installed |

### 4.1 USB VID/PID hints

Common USB-serial bridges used on ESP32 boards:

| Bridge | VID:PID |
| --- | --- |
| Silicon Labs CP210x | `10c4:ea60` |
| WCH CH340 | `1a86:7523` |
| WCH CH9102 | `1a86:55d4` |
| FTDI FT232 | `0403:6001` |

Native USB:

| Device | VID | Notes |
| --- | --- | --- |
| Espressif native USB (USB Serial/JTAG or USB OTG) | `303a` | Used by ESP32-S2, S3, C3, C6 and other native USB chips |
| Raspberry Pi RP2040 / RP2350 in BOOTSEL | `2e8a` | Shows as a USB drive |

These ids are common values. [Likely] They must be checked on real boards during bench tests. A bridge chip does not tell the ESP32 model, because many boards use the same bridge. So VID/PID only picks the driver and the next step.

The catalog board files list `usb` as `native usb`, `usb-serial`, `native usb or usb-serial`, or `null` when not confirmed.

### 4.2 ESP chip id from the ROM bootloader

- The app puts the ESP32 into its ROM bootloader, or connects while it is there, using the same serial protocol esptool uses.
- It reads the chip identification (magic value or chip id, depending on the chip generation) and maps it to a catalog board id such as `esp32`, `esp32-s3` or `esp32-c6`.
- Entering the bootloader can reset the board. The app warns about this before it does it on a board that may be running something.
- If the chip cannot be read, the app says "unknown" and lets the owner pick the model. It never guesses.

### 4.3 Pico BOOTSEL mass storage

- A Pico held in BOOTSEL mode shows up as a USB drive (RP2040 drives are named `RPI-RP2`). [Likely]
- The drive holds an info file (`INFO_UF2.TXT`) that names the board and bootloader. The app reads it to tell Pico, Pico W, Pico 2 and Pico 2 W apart. [Likely]
- A Pico running MicroPython does not show this drive. In that case the app can use `VB1 status` if victorbridge.py is running, or ask the owner to put the board in BOOTSEL mode.

### 4.4 VB1 status reply

- Works for Linux boards (Raspberry Pi over a serial link) and MicroPython boards running victorbridge.py.
- The app sends `VB1 status` and reads one `VB1 ` JSON line.
- Optional `board` and `platform` fields help name the board. They do not prove which firmware is safe to flash.

### 4.5 Raspberry Pi boards

- A Raspberry Pi does not normally show up as a flashable USB device to a phone, except some models in USB boot modes.
- For Pis, the owner picks the model, or the app reads it from a running Pi over the network later. The normal install path is an SD card.

## 5. Catalog sync

- **Bundled snapshot:** the app ships with a copy of `catalog/` from a known commit. It works offline.
- **Optional fetch:** off by default. The owner can turn it on in Settings to fetch the catalog from GitHub, pinned to a commit SHA, never to a moving branch name. The app records the SHA it uses.
- The app checks fetched files with the same rules as `tools/check_catalog.py`: known board ids, allowed flash methods, no secret-looking keys, and valid SHA-256 values.
- If a fetch fails or a file is invalid, the app keeps the last good catalog.
- Firmware files are checked against the VB-09 manifest SHA-256 values before use.

## 6. Flash paths

Each catalog `flash_methods` value maps to a later task.

| Flash method | Boards | How | Task |
| --- | --- | --- | --- |
| `otg-serial` | ESP32 family | Phone talks to the ROM bootloader over USB OTG with an esptool-compatible protocol written in Kotlin. Checks manifest offsets and SHA-256 before writing, and verifies after writing | VB-11 |
| `uf2` | Pico boards | Board in BOOTSEL mode shows a USB drive. The app copies the UF2 file to it using the Android file picker or USB mass storage access | VB-12 |
| `sd-image` | Raspberry Pi boards | Write an image to a microSD card with a USB card reader on the phone, or use the PC helper | VB-12 or VB-14 |
| `rpiboot` | Compute Module 4 | Write eMMC over USB with rpiboot. Later, and may need the PC helper | VB-12 (later) |
| `ota` | Boards already running VictorBridge firmware | Update over Wi-Fi with pairing and signed updates | VB-13 |
| `pc-esptool` | ESP32 family | Flash from a PC with esptool, or have the PC helper prepare files for the phone | VB-14 |

For `otg-serial`:

1. Get the files and `manifest.json` (bundled, downloaded, or from the PC helper).
2. Check every file's size and SHA-256 against the manifest before writing.
3. Check that the manifest `chip` matches the detected chip. If not, stop.
4. Ask for confirm.
5. Write each file at its manifest offset.
6. Verify after writing (section 7).

## 7. Safety

- **Explicit confirm** before every flash and every update. The confirm screen names the board and the project.
- **Never auto-flash.** Plugging in a board never starts a write.
- **Checksum verify** before writing (file matches manifest) and after writing (flash contents match the file).
- After writing, the app reads back the flash and compares MD5 or SHA-256 where the bootloader supports it. If read-back is not possible, it says "written, not verified". [Likely]
- **Erase warning:** normal flashing writes only the files in the manifest and does not erase the whole chip. A full chip erase is offered as a separate action. It deletes everything on the board, including saved settings, so it sits behind an extra warning and its own confirm.
- **Backup:** before writing, the app offers to read the current flash and save a backup file on the phone, so the owner can restore it. The owner can skip the backup. Backups can hold saved Wi-Fi details, so they stay on the phone and are never uploaded. Reading a full flash can be slow. [Likely]
- **Wrong board:** if the detected chip does not match the project, the app refuses to flash.
- **Power and cable:** warn the owner to keep the phone and board connected until the write ends.
- Logs never include passwords, serial numbers, MAC addresses or raw provisioning data.

## 8. Permissions and Android versions

- Uses Android USB host mode. The phone must support USB OTG.
- No root needed.
- Android asks the owner for permission to use each USB device. The app asks only when a board is used.
- Minimum Android 8.0 (API 26), decided on Dec 27, 2026. Target the current Android API level at the time of the build.
- Network permission only for optional catalog fetch, OTA and the PC helper.
- Storage: use the Android file picker for UF2 drives, SD cards and backups, so the app does not need broad storage access. [Likely]

## 9. Credentials

- Wi-Fi details are entered on the device only.
- Saved Wi-Fi details, if the owner chooses to save them, are kept encrypted with a key held in the Android Keystore.
- Credentials are never logged, never uploaded, and never written to the catalog or reports.
- The app follows the VB-05 rules: no echo, bounded input, and forget removes stored details.

## 10. Offline-first

- The bundled catalog and bundled or cached firmware files work with no internet.
- Fetching from GitHub, the PC helper and OTA are optional extras.
- If the network is missing, the app says so and keeps working with local files.

## 11. Branding

- Dark neon theme only: background `#0B0F1A`, cyan `#00E5FF`, magenta `#FF2BD6`.
- No white backgrounds.
- English only, plain simple words.

## 12. Standalone

VictorBridge works on its own. Other fleet apps are optional add-ons:

- [victorious-flash](https://github.com/Victorious93/victorious-flash): optional PC tool for writing Raspberry Pi SD cards (VB-14).
- [VictorCloud](https://github.com/Victorious93/VictorCloud): a catalog entry for a Pi home cloud. Its phone app may later link to the Android Manager, but neither needs the other.
- Optional AI layer (VB-15): read-only help first, such as explaining a detected board or an error. Any flash still needs the owner's confirm.

## 13. Proposed tech stack

All choices are proposals.

| Part | Proposal |
| --- | --- |
| Language | Kotlin |
| UI | Jetpack Compose, Material 3 with the dark neon colors |
| USB serial | [usb-serial-for-android](https://github.com/mik3y/usb-serial-for-android), MIT license, latest release 3.12.0 checked on Dec 27, 2026. It supports CP210x, CH34x, FTDI and CDC devices. [Certain] for the license |
| ESP flashing | esptool-compatible protocol in Kotlin, written for this app (VB-11) |
| JSON | kotlinx.serialization or the Android built-in JSON parser |
| Storage of secrets | Android Keystore |
| Package name | `com.victorious.victorbridge` |
| Build | Gradle, with CI building a debug APK and running unit tests |

## 14. Where the app code will live

Decision (Dec 27, 2026): the app code lives in an `android/` folder in this repo.

The two options that were considered:

1. **`android/` folder in this repo (chosen).** The app reads the catalog in `catalog/`, so app and catalog changes can land together and be checked by the same CI. One repo is easier to follow for a catalog-driven app.
2. **A separate repo.** Keeps this repo small and lets the app have its own release cycle, but catalog changes would need matching changes in two repos.

A separate repo was not chosen.

## 15. Test plan

### 15.1 CI tests (no hardware)

- Unit tests for catalog loading, filtering projects by board, and rejecting invalid catalog files.
- Unit tests for parsing `VB1 status` replies, including replies over 4096 bytes and broken JSON.
- Unit tests for manifest checks: offsets, sizes and SHA-256 mismatch.
- Unit tests for VID/PID and chip id mapping tables, using sample values.
- Unit tests that check logs and saved files never contain passwords.
- Build a debug APK in CI.

### 15.2 Bench tests (real phone and boards)

- Detect each ESP32 board over OTG with each common bridge and native USB.
- Detect each Pico in BOOTSEL mode.
- Read `VB1 status` from a MicroPython board and a Pi.
- Flash one ESP32 over OTG, verify, and boot it.
- Copy a UF2 file to a Pico.
- Write a Pi SD card with a USB card reader.
- Unplug during a write and check the error message.
- Check that confirm is always required and nothing flashes on plug-in.
- Check logs for secrets.

None of these tests have been run. [Certain]

## 16. Decisions (owner, Dec 27, 2026)

1. **Where the app code lives:** in an `android/` folder in VictorBridge.
2. **Minimum Android version:** Android 8.0 (API 26).
3. **Backup before writing:** the app offers a backup of the current flash before writing, and the owner can skip it.
4. **Full chip erase:** a full chip erase is offered, behind an extra warning and its own confirm. Normal flashing writes only the files in the manifest.
5. **GitHub catalog fetch:** off by default. The owner can turn it on in Settings.
