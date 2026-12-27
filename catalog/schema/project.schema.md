# Project entry schema

Each file in `catalog/projects/` is one project. The file name must be `<id>.json`. Files are JSON objects. `tools/check_catalog.py` enforces these rules.

| Field | Type | Rules |
| --- | --- | --- |
| `id` | string | Lowercase letters, digits and single dashes. Same as the file name. Unique. |
| `name` | string | Display name. Not empty. |
| `source` | object | `repo` (`owner/name`), `ref` (branch, tag or commit), optional `path` (folder inside the repo). |
| `boards` | list of strings | One or more board ids from `catalog/boards/`. No duplicates. |
| `runtime` | string | For example `esp-idf`, `micropython`, `raspberry-pi-os`. |
| `build` | object | `where`: `pc`, `ci`, `pc-or-ci`, `phone` or `none`. `steps`: list of plain build steps (may be empty). |
| `artifacts` | list of objects | May be empty. Each item: `file` (relative path), `offset` (null, nonnegative integer, or hex string like `0x10000`), `sha256` (null or 64 lowercase hex characters), optional `size` (positive integer, bytes). These match the items in the CI firmware manifest; see [docs/manifest.md](../../docs/manifest.md). Checksums change with every build, so entries may leave this list empty and point to the CI artifact instead. |
| `flash_methods` | list of strings | One or more of `otg-serial`, `pc-esptool`, `uf2`, `sd-image`, `rpiboot`, `ota`. Each must be allowed by every listed board. |
| `setup_contract` | string | `vb1`, `fleet-v1` or `none`. |
| `status` | object | `implemented`, `built`, `ci_tested`, `physically_verified`: each true or false. Optional `bench_note` string. If `physically_verified` is true, `bench_note` must say what was tested. |
| `credentials_needed` | boolean | `true` if setup asks the owner for credentials. Never store the values. |
| `notes` | string | Optional plain notes. |
| `example` | boolean | Optional. `true` marks a file as an example, not a real entry. |

## Secret rules

No key anywhere in the file may look like a secret or identifier: names containing `password`, `passwd`, `psk`, `token`, `secret`, `api_key` or `private_key`, or serial number or MAC address keys, are errors. `credentials_needed` must be true or false.

Unknown fields give a warning, not an error.

## Example shape

```json
{
  "id": "my-project",
  "name": "My project",
  "source": {"repo": "owner/name", "ref": "main"},
  "boards": ["esp32-s3"],
  "runtime": "esp-idf",
  "build": {"where": "pc", "steps": []},
  "artifacts": [],
  "flash_methods": ["pc-esptool"],
  "setup_contract": "none",
  "status": {"implemented": false, "built": false, "ci_tested": false, "physically_verified": false},
  "credentials_needed": false
}
```
