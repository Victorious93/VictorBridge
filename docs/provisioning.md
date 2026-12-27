# VictorBridge local provisioning design (VB-05)

Status: design only. Nothing in this document is implemented, built, or certified on any board. It defines behavior before any configuration feature is enabled, as required by milestone 1 in [ROADMAP.md](../ROADMAP.md).

## Scope

This design covers how an owner gives a VictorBridge board Wi-Fi credentials over a local link, how those credentials are stored without being echoed, how they are forgotten, how reconnects are bounded, and what happens on failure.

Out of scope: cloud accounts, remote relays, Bluetooth or SoftAP provisioning portals, USB networking behavior (VB-06), and any change to the VB1 wire contract.

## VB1 wire contract stays unchanged

- The host still sends `VB1 status` at 115200 baud.
- The board still replies with one line: `VB1 ` followed by a single JSON object with integer `version` 1 and a `links` array. Each link is [nonempty name, state string, true/false/null].
- The maximum serial line length stays 4096 bytes before LF, including the prefix and optional CR.
- Optional `board`, `platform` and `warning` fields keep their current meaning.
- This design adds no firmware command. Any future provisioning command needs its own reviewed contract change and must not alter the `status` reply.

## Principles

1. Local only. Provisioning happens over a physical link the owner controls (USB serial or the board console). No network listener accepts credentials.
2. Explicit owner action. Nothing is configured automatically, and pairing alone grants nothing.
3. No credential echo. Passwords are never printed, logged, returned in status, or included in error messages.
4. Standalone by default. A board with no stored credentials keeps working as a status-only device.
5. Fail closed. On any error the board keeps its previous valid configuration or stays unconfigured. It never falls back to an open or guessed network.

## Local pairing

- A board starts unpaired for configuration. Reading status does not require pairing.
- Pairing for configuration requires a physical presence step on the board, such as pressing a button within a short window, or a one-time code shown only on a local display or printed once on the local console at the owner's request. Boards without a button or display use a physical re-plug or reset window.
- A successful presence step opens a configuration window of limited time (proposed: 120 seconds). The window closes on success, timeout, disconnect, or reboot.
- Outside that window, configuration requests are refused with a generic error that does not say whether credentials are stored.
- Pairing is per board and per owner session. It is not inherited by other boards, and it grants no shell, root, or control capability.

## Credential input and storage with no echo

- The password is read with local echo disabled. If the input path cannot disable echo, provisioning is refused rather than showing the password.
- Input length is bounded (SSID up to 32 bytes, password up to 64 bytes, following Wi-Fi limits). Over-length input is rejected and discarded.
- The input buffer is wiped after it is stored or rejected.
- Credentials are stored only in the board's local persistent storage (for example NVS on ESP32 or the MicroPython filesystem on boards without NVS). On ESP32 targets, flash encryption should be enabled for production boards; until then the design treats stored credentials as readable by anyone with physical flash access.
- Credentials are never written to `secrets.py` in a checkout, never committed, and never copied into logs or bench reports.
- Status and any future query report only whether a network is configured, never the SSID password and never the raw stored data. Whether the SSID itself may be shown is an open decision (see below).

## Forget

- A `forget` action removes the stored credentials and disconnects from the configured network.
- Forget requires the same physical presence step as provisioning.
- After forget, the board returns to the unconfigured standalone state and does not reconnect.
- Forget wipes the stored record, not just a flag. If wiping fails, the board reports failure and treats the credentials as still present.
- Forget does not change other boards or host settings.

## Bounded reconnects

- After a disconnect or failed join, the board retries a limited number of times (proposed: 5 attempts) with increasing delay (proposed: 1, 2, 4, 8, 16 seconds).
- When the limit is reached, the board stops retrying and stays disconnected until the owner acts (reboot, re-plug, or a new configuration window).
- Retries never switch to a different network and never start an access point.
- Reconnect attempts do not log the password or full connection details.

## Failure behavior

| Failure | Required behavior |
| --- | --- |
| Wrong password or network not found | Stop after the bounded retries, keep stored credentials, report a generic failure without credential details |
| Configuration window timeout | Discard any partial input, wipe buffers, keep previous configuration |
| Invalid or over-length input | Reject, wipe buffers, keep previous configuration |
| Storage write failure | Keep previous valid configuration, report failure |
| Power loss during save | On next boot use either the old record or the new record, never a partial one |
| Serial disconnect during provisioning | Close the configuration window, wipe buffers |
| Status inventory unavailable | Unchanged from today: report the existing warning, no credential data |

## Threat model

Assets: Wi-Fi credentials, the board's network access, and the owner's trust that the board does not leak secrets.

Assumed attackers and mitigations:

- Someone reading the serial console or logs: echo disabled, no credential logging, generic errors.
- Someone with temporary physical access to the serial port: configuration requires the physical presence step and a short window.
- Someone with physical access to flash: mitigated only by flash encryption where available; otherwise stored credentials are considered exposed. Document this limit.
- A malicious USB host: the host can already reset the board and open the REPL, as the README warns. Provisioning adds no new remote path, but a host that can also perform the presence step can reconfigure the board. Keep boards on trusted local connections.
- Network attackers: provisioning has no network listener, so remote attackers cannot submit credentials.
- Logs and reports: bench reports and CI logs must not contain credentials, serial numbers, or raw provisioning logs.

Not covered: side-channel attacks, compromised firmware supply chain, and attacks on the Wi-Fi network itself.

## Acceptance checks for a future implementation

These are checks to run later. None have been run.

1. Provision over local serial inside the presence window; confirm the password never appears on the console or in logs.
2. Try provisioning outside the window; confirm refusal with a generic error.
3. Enter a wrong password; confirm retries stop at the limit and the board stays disconnected.
4. Run forget; confirm credentials are removed and the board does not reconnect after cold boot.
5. Cut power during save; confirm the board boots with a complete old or new record.
6. Confirm `VB1 status` replies are byte-compatible with the current contract before and after provisioning.

Record board revision, runtime version, command, expected and actual results, and cold-boot behavior. Do not mark support based on design or compilation alone.

## Open decisions

- Whether status may show the configured SSID (never the password).
- Exact presence step for boards without a button or display.
- Final retry count, delays, and configuration window length.
- Whether MicroPython boards store credentials in a file and how that file is protected.
