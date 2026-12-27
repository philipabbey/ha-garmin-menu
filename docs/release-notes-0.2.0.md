# Garmin Menu 0.2.0

Give each GarminHomeAssistant watch its own read-only key and choose which
private JSON menu it receives. Use a shared file for two watches or build
a separate menu for each. Existing menu URLs stay the same.

- Switch files without changing keys. Replace or revoke one key independently.
- Check **Reconfigure** for the most recent response time and count since load.
- Get English and Danish setup instructions, a sample menu and local icons.

## Upgrading from 0.1.0

Back up Home Assistant first. The public file option has been removed.
Make sure your menu is at `/config/data/garmin/garmin_iq_menu.json` before
installing. The upgrade keeps your existing key and URL. It never moves or
deletes a public copy. After testing a fresh watch download, remove any old
copy from `www`. Restoring a pre-upgrade backup is required for a downgrade
to the old entry format.

See the [installation guide](https://github.com/tjuuljensen/ha-garmin-menu#readme)
for Marketplace, HACS, manual setup and Connect IQ settings.
