# S3 firmware: VB1 status (VB-06)

Status: implemented and built by CI only. Not flashed or tested on a board yet.

## What it does

`components/vb_status` is a small ESP-IDF component. `build-s3.sh` copies it into the pinned Espressif wireless NIC example and adds it to the example's `main` component. The component links with `--wrap=app_main`, so after the upstream `app_main` sets up the bridge, a task starts that reads the serial console.

When the task reads a line equal to `VB1 status` (ending in CR or LF), it writes one line:

```
VB1 {"version":1,"board":"esp32-s3","platform":"esp-idf","links":[["usb_ncm","up",false],["wifi_sta","no_ip",true],["nat","on",null]]}
```

The line ends with CRLF. Other input is ignored. Lines longer than 64 bytes are ignored.

The console is the default ESP-IDF console, UART0 at 115200 baud. Use the board's UART port, not the native USB port, which carries the USB network link.

## Links

| Name | State | Wireless flag |
| --- | --- | --- |
| `usb_ncm` | `up` when a USB host has mounted the device, `down` when not, `unknown` if the USB netif is missing | `false` |
| `wifi_sta` | `up` when connected and it has an IP, `no_ip` when connected without an IP, `down` when not connected, `unknown` if the station netif is missing | `true` |
| `nat` | `on` or `off` from the NAPT flag on the USB netif, `unknown` if that cannot be read, `off` if NAPT is not compiled in | `null` |

The reply never includes the SSID, password, MAC address or IP address. The component does not log anything and does not change any setting.

## Secret-free logging

The upstream bridge logs the saved station password and SSID at info level. `build-s3.sh` sets the default and maximum log level to warning, so those info logs are compiled out. The upstream `app_main` raises the runtime level to info, but that cannot bring back logs removed at compile time. This still needs a bench check.

## Build

Same as before: `bash build-s3.sh` in an activated ESP-IDF 5.5.2 environment. The script fails if the `vb_status` library is not produced.

## Host tests

`python3 -m unittest -v` builds `vb_format.c` with the system C compiler and checks that every combination of states makes a line that passes the validator in `victorbridge.py`.

## Bench checks still needed

None of these have been run.

1. Flash a test board with no saved credentials, or with test credentials only. Use a board with separate UART and native USB ports.
2. Run `python3 victorbridge.py status --serial PORT` on the UART port and confirm one valid VB1 reply.
3. DHCP: connect the native USB port to an Ubuntu host and confirm the host gets an address from the board.
4. DNS: confirm the host can resolve names through the board while the station is online.
5. Reconnect: unplug and replug USB, and drop and restore Wi-Fi. Confirm status changes and traffic recovers.
6. Secret-free logging: capture the UART log from boot through connect and reconnect, and confirm no password or SSID appears. Keep raw logs private.
7. Repeat the status check after a cold boot.

Record board revision, runtime version, command, expected and actual results, and cold-boot behavior.
