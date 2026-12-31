<p align="center"><img src="assets/logo/victorbridge-logo.jpg" alt="VictorBridge logo" width="320"></p>

# VictorBridge

One Linux command for inspecting a Raspberry Pi or a connected microcontroller. This first prototype reports board identity and link status. It does not change network settings.

## Try it

On Raspberry Pi OS or Ubuntu with Python 3, run from this checkout:

```sh
python3 victorbridge.py status
python3 victorbridge.py capabilities
python3 -m unittest -v
```

For an ESP32 or Pico, install the [MicroPython firmware for the exact board](https://micropython.org/download/). Back up existing files and firmware first. Run victorbridge.py on the board as main.py. Close the editor's serial monitor and use the actual Linux serial port:

```sh
python3 victorbridge.py status --serial /dev/ttyACM0
python3 victorbridge.py capabilities --serial /dev/ttyACM0
```

`capabilities` summarizes the existing status reply on the host. `detected` includes disconnected wireless interfaces. `not_detected` means the inventory exposed none. `unknown` means discovery was incomplete and no wireless interface was confirmed. This does not establish onboard radio support, USB gadget mode or internet connectivity.

UART bridge boards often appear as /dev/ttyUSB0. Use a data cable and a trusted local serial connection. Opening a port may reset the board. Ctrl-C in a serial console stops the MicroPython loop. The serial console can expose a REPL, so keep it private.

The host sends `VB1 status` at 115200 baud. The reply begins with `VB1 ` followed by one JSON object. Each links entry contains interface name, state and wireless flag (null when unknown). Linux reports kernel operational state. MicroPython reports station connectivity and leaves the existing connection alone. Neither proves internet access.

## S3 USB networking experiment

This separate ESP-IDF build replaces MicroPython if flashed. Run `bash build-s3.sh` in an activated ESP-IDF 5.5.2 environment with Git and internet access. The script checks out [Espressif's wireless NIC example](https://github.com/espressif/esp-iot-bridge/tree/32c8d80bdbb4e8699269086775d8358c80f574cc/examples/wireless_nic) at a fixed revision into a fresh .build directory and checks the generated configuration before compilation. Component dependencies resolve at build time.

Build only. The target is a native USB network interface with IPv4 NAT over a 2.4 GHz station. Use a board with separate UART and native USB ports for bench testing. Web provisioning and SoftAP are disabled. No VictorBridge credential provisioning yet. Use an isolated test board without saved credentials. Upstream Wi-Fi helpers can log secrets at info level. Keep logging restricted and never publish raw logs.

## Board catalog

[Pyra Claw hardware downloads](catalog/README.md#pyra-claw-hardware-downloads) cover the Pi 5 setup card and classic ESP32 wake node. Run `python3 tools/pyra_release.py` to check both downloads without flashing.

The [catalog](catalog/README.md) lists board models and projects. It has one file per ESP32, Pico and Raspberry Pi model in `catalog/boards/`, and project entries in `catalog/projects/`, starting with the VB1 status firmware for the ESP32-S3, the [VictorCloud](https://github.com/Victorious93/VictorCloud) home cloud entry for the Raspberry Pi 4 and Pi 5, and entries for MicroPython (ESP32 family and Pico), VictorModem, Pyra Claw, BakerPi, the VictorLinux Pi edition and Raspberry Pi OS. `python3 tools/check_catalog.py` checks the files, and CI runs it too. The catalog only describes boards and projects. It does not flash anything.

The S3 CI job also uploads the built firmware files and a manifest with flash offsets, sizes and SHA-256 values. See [docs/manifest.md](docs/manifest.md).

The planned Android Manager, where the phone is the controller for flashing boards, is described in [docs/android-manager.md](docs/android-manager.md). It is a design only.

See [ROADMAP.md](ROADMAP.md) for board targets and acceptance tests.

## Security checks

`.github/workflows/security-scan.yml` scans for committed secrets (gitleaks, full git history) and known-vulnerable dependencies (osv-scanner, plus direct Gradle dependencies) on every pull request, on pushes to `main` and weekly. It is report-only: findings show as warnings and in the run summary, with secret values redacted, and never block a merge.
