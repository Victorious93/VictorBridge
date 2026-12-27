# Firmware manifest format

VB-09 adds a manifest for firmware built in CI. After the ESP32-S3 build, CI runs `tools/make_manifest.py` and uploads the flashable `.bin` files and `manifest.json` as one Actions artifact named `vb1-status-s3-firmware`. Nothing is published as a release.

## File

`manifest.json` is a JSON object:

| Field | Type | Meaning |
| --- | --- | --- |
| `format` | string | Always `victorbridge-manifest` |
| `version` | integer | Always `1` |
| `project` | string | Catalog project id, for example `vb1-status-s3` |
| `source_commit` | string | Commit of this repo that was built, 7 to 40 lowercase hex characters. On a pull request this is the head commit of the PR branch |
| `chip` | string | Chip from `extra_esptool_args.chip` in the build's `flasher_args.json`, for example `esp32s3` |
| `flash_settings` | object | `flash_mode`, `flash_freq` and `flash_size` from `flasher_args.json` |
| `artifacts` | list | One item per flashable file, sorted by offset |

Each item in `artifacts`:

| Field | Type | Meaning |
| --- | --- | --- |
| `file` | string | Path of the `.bin` relative to the build folder, for example `bootloader/bootloader.bin` |
| `offset` | string | Flash offset as a lowercase hex string like `0x10000`, taken from the keys of `flash_files` in `flasher_args.json` |
| `size` | integer | File size in bytes |
| `sha256` | string | SHA-256 of the file, 64 lowercase hex characters |

## Example shape

The values below are placeholders, not a real build.

```json
{
  "format": "victorbridge-manifest",
  "version": 1,
  "project": "vb1-status-s3",
  "source_commit": "<commit>",
  "chip": "esp32s3",
  "flash_settings": {"flash_mode": "<mode>", "flash_freq": "<freq>", "flash_size": "<size>"},
  "artifacts": [
    {"file": "bootloader/bootloader.bin", "offset": "0x0", "size": 0, "sha256": "<sha256>"},
    {"file": "partition_table/partition-table.bin", "offset": "0x8000", "size": 0, "sha256": "<sha256>"},
    {"file": "<app>.bin", "offset": "0x10000", "size": 0, "sha256": "<sha256>"}
  ]
}
```

## Make and check

```sh
python3 tools/make_manifest.py BUILD_DIR --project vb1-status-s3 --commit "$(git rev-parse HEAD)"
python3 tools/make_manifest.py --check BUILD_DIR/manifest.json
```

`BUILD_DIR` is the folder that holds `flasher_args.json`. The script fails if a listed `.bin` is missing or a path escapes the build folder.

## Catalog entries

A catalog entry's `artifacts` list uses the same item fields: `file`, `offset`, `sha256`, and optional `size`. The checker accepts these fields.

Checksums change with every build, so `catalog/projects/vb1-status-s3.json` keeps `artifacts` empty and does not store checksums. To get the real files, offsets and SHA-256 values for a commit, open the `s3` job of the "VictorBridge checks" run for that commit and download the `vb1-status-s3-firmware` artifact. Check each file against the `sha256` in its `manifest.json`.
