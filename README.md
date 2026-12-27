<picture>
  <source media="(prefers-color-scheme: dark)" srcset="custom_components/garmin_menu/brand/dark_logo.png">
  <img alt="Garmin Menu" src="custom_components/garmin_menu/brand/logo.png" width="370">
</picture>

# Private menus for GarminHomeAssistant

Keep the JSON menu for [GarminHomeAssistant](https://github.com/house-of-abbey/GarminHomeAssistant)
outside Home Assistant's public `www` folder. Each watch downloads its menu
over HTTPS using a separate read-only key. Two watches can use the same file
or different menus. Edit a file and refresh the watch to see the changes.

This independent community integration works with the GarminHomeAssistant
**application** and its custom HTTP headers. The key grants access to one
menu. The app still needs its usual Home Assistant API URL and access token
to read states and run actions.

## Install

You need Home Assistant 2025.1.4 or newer, a trusted HTTPS address reachable
from the watch or paired phone, and a free custom header in Connect IQ.

- **Marketplace** (Home Assistant 2026.11 and newer). Open **Settings >
  Marketplace > Add from link**, enter `tjuuljensen/ha-garmin-menu`, select
  **Add**, then install **Garmin Menu**.
- **HACS** (earlier releases). Open **HACS > ⋮ > Custom repositories**.
  Add `https://github.com/tjuuljensen/ha-garmin-menu` as an **Integration**,
  then find and download **Garmin Menu**.
- **Manual**. Copy the complete `custom_components/garmin_menu` folder from
  the [release](https://github.com/tjuuljensen/ha-garmin-menu/releases) into
  `/config/custom_components/`.

Restart Home Assistant once after installation. If upgrading from 0.1.0,
read the [upgrade instructions](#upgrade-from-010) first.

## Set up your first watch

1. Create `/config/data/garmin/`. Save your menu there as
   `garmin_iq_menu.json`. You can start with the
   [example menu](examples/garmin_iq_menu.json). Replace the example light
   and temperature sensor with your entity IDs.
2. Go to **Settings > Devices & services > Add integration > Garmin Menu**.
   Give the watch a distinct name. Enter just the filename and select **Submit**.
3. Save the displayed key privately, then submit to finish setup. Home Assistant
   retains a digest and cannot show the key again. Do not share a screenshot
   of this step.

<img src="docs/assets/setup.png" width="480" alt="Home Assistant setup with the watch name and menu filename">

### Connect IQ settings

In the **Connect IQ Store** app on your phone, open **Device > My Device Apps >
HomeAssistant > Settings**. Keep the existing API URL and token. Under
[User supplied HTTP headers](https://github.com/house-of-abbey/GarminHomeAssistant/blob/main/HTTP_Headers.md),
use either free pair of name and value fields.

| Setting | Enter |
| --- | --- |
| URL for menu configuration (JSON) | `https://your-ha-host/api/garmin_menu` using your own HA host |
| User supplied HTTP-Header 1: Name | `X-Garmin-Menu-Key` |
| User supplied HTTP-Header 1: Value | The key alone, without quotes or a Bearer prefix |

Enable **Clear the existing cache next time**. Save, sync and reopen the watch
app. Check a live value and an action. Open **Reconfigure** in HA and check
the response count. When migrating from a public menu, remove the old file
from `www` after testing and verify its old URL returns 404.

**Keep the key private.** Connect IQ displays the value and can send custom
headers with other requests. Use only trusted HTTPS destinations for both
URLs. Avoid redirects and exclude this header from proxy logs. Never put
the key in a URL, a menu file or an issue. See [security guidance](SECURITY.md).

## Manage watches

For another watch, open **Garmin Menu > Add service**. Use a new name and
its own key. The URL stays the same. The key selects the menu.

Open the watch entry's **⋮ > Reconfigure** to see when HA last served that
menu and how many successful responses it prepared since the entry loaded.
A dash means no successful responses yet. These figures reset on reload or
restart and do not prove the watch rendered the menu. Download diagnostics
for a machine-readable copy.

<img src="docs/assets/manage.png" width="480" alt="Reconfigure showing the last successful response, menu filename and optional key rotation">

- To switch files, change the filename and leave **Replace this watch’s key**
  unchecked. Menu edits need no restart.
- To replace a lost key, select the checkbox, save the new key and confirm.
  Update Connect IQ. Cancel before confirming to keep the old key.
- To revoke access immediately, disable or delete the watch entry. The JSON
  stays on disk and other watches keep working.

## Menu files and troubleshooting

Use a regular UTF-8 JSON file up to 1 MiB with an object containing an
`items` array. Use 1 to 120 ASCII letters, digits, hyphens or underscores
before `.json`, starting with a letter or digit. Subfolders, links and
paths outside the private directory are rejected. The watch may have a
smaller memory limit. See the [menu format](https://github.com/house-of-abbey/GarminHomeAssistant#dashboard-definition)
for supported items.

| Symptom | Check |
| --- | --- |
| Invalid flow specified | Close the stale setup dialog, refresh HA and start again. Save the key from the new flow. |
| HTTP 401 | Expected in a browser without the key. Check the header, enabled entry and current key on the watch. |
| HTTP 404 | Check the URL, installation, restart and presence of a configured entry. |
| HTTP 503 | Check file location, permissions, size and JSON structure. |
| Watch shows the old menu | Clear the cache in Connect IQ and verify the response time advances. |

## Upgrade from 0.1.0

Back up the integration and HA configuration before upgrading. Existing
entries keep their key and URL. They now read only
`/config/data/garmin/garmin_iq_menu.json`. If you used the public file
option, copy your file into that private location **before** upgrading.
A missing file produces 503. There is no public fallback or automatic
deletion. After a successful refresh, remove any old copy from `www`.

[Changelog](CHANGELOG.md) · [MIT license](LICENSE) · [Report a bug](https://github.com/tjuuljensen/ha-garmin-menu/issues)

Garmin Menu is independent of Garmin, Home Assistant and the GarminHomeAssistant project.
