# VictorBridge contributor roadmap

[Board matrix and milestones](../ROADMAP.md) · [Open pull requests](https://github.com/Victorious93/VictorBridge/pulls)

## Coordination

Use the live PR list to confirm ownership. Before editing a shared file, check active branches and open a draft PR naming the task, owner and files. Update this table in the same change. After merge, keep physical verification separate from implementation status. Never commit real credentials, serial numbers or raw provisioning logs.

| ID | Owner or availability at planning time | Scope and files | Completion evidence |
| --- | --- | --- | --- |
| VB-01 | Codex · [branch PR](https://github.com/Victorious93/VictorBridge/pulls?q=is%3Apr+head%3Acodex%2Fvb1-capabilities) | victorbridge.py, test_capabilities.py, README and roadmaps | Nine local tests passed. Run both commands against real boards next |
| VB-02 | Open | build-s3.sh and CI workflow | Clean IDF build with USB, station and NAT flags verified. Record versions and run URL |
| VB-03 | Open | docs/bench/pi.md | Capture Pi Zero v1.3 with and without adapter, Zero 2 W, Pi 4 and 5. Compare with kernel inventory |
| VB-04 | Open | docs/bench/mcu.md | Compare Pico and Pico 2 with W variants and ESP32 family. Record console type, reset and reconnect |
| VB-05 | Open | docs/provisioning.md | Define local pairing, credential storage, forget and failure behavior before enabling configuration |
| VB-06 | Depends on VB-02 and VB-05 | firmware/s3/ | Port status and verify DHCP, DNS, reconnect and secret-free logging on a bench board |

## Shared contract

VB-01 adds a host command only. Continue sending `VB1 status` and returning a single VB1-prefixed JSON line with integer version 1 and a links array. Each link has a nonempty name, state string and true, false or null wireless flag. Maximum serial line length is 4096 bytes before LF, including prefix and optional CR. Preserve optional board, platform and warning fields. No new firmware command is required.

Use `python3 -m unittest -v` for host changes. For hardware tests record revision, runtime, command, expected and actual results, and whether the check survived a cold boot. Note untested boards explicitly.
