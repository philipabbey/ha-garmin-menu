# Security

## Scope

Garmin Menu protects one private JSON document per key. It uses a dedicated
authentication check on a single GET route. Home Assistant login cookies and
bearer tokens alone cannot authorize a download. This route does not use HA's
normal sign-in controls. Apply request limits at the reverse proxy if needed.

Each random 128-bit key is generated in Home Assistant. The integration stores
only its SHA-256 digest in the config entry. The key is visible during setup
and in Connect IQ. Treat the watch, phone, HTTPS endpoints and any forwarding
proxy as trusted. Do not log request headers. A compromised key can disclose
menu contents until revoked. Disable the entry immediately, then replace the
key or create a new entry. Key rotation cannot erase cached copies.

Serve only trusted menu files. They can direct actions using the app's separate
Home Assistant credentials. Keep write access restricted to trusted administrators.
The integration does not upload files, render templates or execute menu actions.
It checks the top-level structure and does not validate every watch command.

The integration does not protect files in `www`, public repositories, backups
or third-party menu editors. Remove old copies separately. Diagnostics include
a UTC timestamp and response count. Inspect any HA-generated report before
sharing it.

## Reporting

Use [private vulnerability reporting](https://github.com/tjuuljensen/ha-garmin-menu/security/advisories/new)
for suspected vulnerabilities. Include the affected version, a minimal
reproduction with invented data and the impact. Never include a key, real
menu, access token, host address or unredacted logs. Use the latest release
for security fixes.
