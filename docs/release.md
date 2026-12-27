# GitHub and Marketplace release checklist

## Ownership and rollback

| Area | Contract |
| --- | --- |
| Source | `tjuuljensen/ha-garmin-menu` on GitHub, branch `main`. Only this repository owns the integration. |
| Package | `custom_components/garmin_menu/` at the release tag. Marketplace and HACS install the directory. No generated ZIP is required. |
| Consumer | GarminHomeAssistant GET requests to `/api/garmin_menu`. A separate key selects each profile. |
| Private state | User-managed files under `/config/data/garmin/` and HA-managed config entries. Keep both out of release artifacts. |
| Activation | User-initiated installation and Core restart. CI is read-only and never deploys to HA. |
| Recovery | Back up the integration and HA config before upgrading. Restore the matching backup for a downgrade across config-entry versions. Never move a menu back to public storage. |

## Prepare 0.2.0

- [ ] Review the Git history and author email before publishing. Confirm
  that only generic examples and demo screenshots are present.
- [ ] Verify the [test matrix](../CONTRIBUTING.md) and run a clean install,
  a private 0.1.0 upgrade and a fresh download on a physical watch. Verify
  the key survives upgrade and changing files. Replace one key and check
  the old key fails while another watch still works.
- [ ] Set the manifest version and release tag to `0.2.0`. Use the
  [release notes](release-notes-0.2.0.md). Check the README, changelog,
  MIT license, diagnostics and branding before tagging.

## Publish after approval

1. Create the empty public repository `tjuuljensen/ha-garmin-menu` with
   default branch `main`. Enable issues and private vulnerability reporting.
   Use the description "Serve private JSON menus to GarminHomeAssistant
   watches with independent read-only keys." Set topics `home-assistant`,
   `home-assistant-custom-component`, `hacs`, `garmin` and `connect-iq`.
2. Connect the reviewed local repository. Inspect `git remote -v` first.
   Add the remote only when absent. Publish the approved commit.

   ```sh
   git remote add origin https://github.com/tjuuljensen/ha-garmin-menu.git
   git push -u origin main
   ```
3. Check all jobs in **Validate Garmin Menu**. Run the Marketplace validator
   without ignored checks and Hassfest against the public repository. Fix
   failures before publishing. Record both passing run URLs.
4. Create a full GitHub release from that same commit with tag `0.2.0`.
   Use the prepared notes. A tag or prerelease alone does not qualify.
   Test **Add from link** with the public URL on a separate HA installation.
   Also test installation via a HACS custom repository for supported older HA.
5. For catalog inclusion, fork [hacs/default](https://github.com/hacs/default)
   from a personal account. Branch from `master`, add
   `tjuuljensen/ha-garmin-menu` alphabetically to the `integration` JSON
   array and follow the current PR template. Include the release URL and
   both validation URLs. Allow maintainer edits. Do not request reviewers.
6. Confirm the listing after the catalog refresh. If a release breaks an
   upgrade, stop recommending it, document recovery and publish a tested
   corrective version. Preserve tags and credential compatibility.

Check the current [Marketplace publishing guide](https://contributors.home-assistant.io/marketplace/guides/integrations/)
and [catalog rules](https://contributors.home-assistant.io/marketplace/guides/catalog/)
before submission.
