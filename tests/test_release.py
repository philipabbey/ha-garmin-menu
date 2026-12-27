"""Check the installable payload, language resources and example."""

import json
import re
import struct
import unittest
from pathlib import Path

from custom_components.garmin_menu.const import DEFAULT_FILENAME, DOMAIN

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / DOMAIN


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def placeholders(mapping):
    return {
        key: placeholders(value)
        if isinstance(value, dict)
        else sorted(re.findall(r"{\w+}", value))
        for key, value in mapping.items()
    }


class ReleaseTest(unittest.TestCase):
    def test_metadata(self):
        manifest = load(COMPONENT / "manifest.json")
        self.assertEqual(manifest["domain"], DOMAIN)
        self.assertEqual(manifest["name"], load(ROOT / "hacs.json")["name"])
        self.assertIn(
            manifest["version"], (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        )
        self.assertFalse(manifest.get("single_config_entry"))
        self.assertTrue(manifest["config_flow"])
        self.assertEqual(manifest["dependencies"], ["http"])
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))

    def test_localizations(self):
        primary = load(COMPONENT / "translations/en.json")
        self.assertEqual(
            placeholders(primary),
            placeholders(load(COMPONENT / "translations/da.json")),
        )
        for step in ("key", "replace"):
            self.assertIn("{menu_key}", primary["config"]["step"][step]["description"])
        self.assertNotIn("use_public_file", str(primary))

    def test_assets_and_example(self):
        for suffix, size in (("", 256), ("@2x", 512)):
            image = (COMPONENT / f"brand/icon{suffix}.png").read_bytes()
            self.assertEqual(struct.unpack(">II", image[16:24]), (size, size))
        self.assertTrue(load(ROOT / "examples" / DEFAULT_FILENAME)["items"])
        self.assertFalse(list(COMPONENT.rglob(DEFAULT_FILENAME)))
