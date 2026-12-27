# Contributing to Garmin Menu

The integration lives in `custom_components/garmin_menu/`. Keep the watch
URL and header stable. A new menu source must be restricted to the private
directory and independent of request parameters. Keep translations in sync
and use fictional data for tests and screenshots.

## Local checks

Use a virtual environment on Linux. For the minimum supported version use
Python 3.12 and `python -m pip install -r requirements_test.txt`. For the
release target use Python 3.14 and `python -m pip install homeassistant==2026.12.3`.

```sh
python -m unittest discover -s tests -v
python -m pip install ruff==0.17.8
ruff check .
ruff format --check .
git diff --check
```

Linux covers the file descriptor and symlink tests. Windows can run the
portable tests in a compatible HA development environment. The symlink
case is skipped there. Use a disposable HA instance when exercising
the UI, key rotation and diagnostics. Do not commit generated credentials,
instance files or screenshots of the key.

Report security problems using [SECURITY.md](SECURITY.md). Follow the
[release checklist](docs/release.md) for publication.
