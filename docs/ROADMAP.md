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

## Shared contract

VB-01 adds a host command only. Continue sending `VB1 status` and returning a single VB1-prefixed JSON line with integer version 1 and a links array. Each link has a nonempty name, state string and true, false or null wireless flag. Maximum serial line length is 4096 bytes before LF, including prefix and optional CR. Preserve optional board, platform and warning fields. No new firmware command is required.

Use `python3 -m unittest -v` for host changes. For hardware tests record revision, runtime, command, expected and actual results, and whether the check survived a cold boot. Note untested boards explicitly.
