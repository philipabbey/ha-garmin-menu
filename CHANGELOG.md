# Changelog

## 0.2.0

- Serve private JSON files from `/config/data/garmin/` only. Remove the public file option.
- Give each watch a separate key on the same endpoint. Share a file or select different files.
- Keep keys when switching files. Confirm key replacement separately.
- Show the most recent response time and count per watch in Reconfigure and diagnostics.
- Reject ambiguous credentials, file links, invalid filenames and oversized menus.
- Migrate version 0.1.0 entries to the private default file without changing the existing key. Copy any public-only menu into private storage before upgrading.
- Include English and Danish setup flows, example menu and local brand assets.

## 0.1.0

- Initial development version with a single menu and dedicated read-only key.
