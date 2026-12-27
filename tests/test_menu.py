"""Exercise the actual HA flow manager and HTTP view with an isolated filesystem."""

import asyncio
import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from aiohttp import TCPConnector, ThreadedResolver, web
from aiohttp.test_utils import TestClient, TestServer
from homeassistant.data_entry_flow import FlowManager, UnknownFlow

from custom_components.garmin_menu import (
    async_migrate_entry,
    async_setup,
    async_setup_entry,
)
from custom_components.garmin_menu.config_flow import GarminMenuConfigFlow
from custom_components.garmin_menu.const import (
    CONF_FILENAME,
    CONF_KEY_DIGEST,
    CONF_ROTATE,
    DEFAULT_FILENAME,
    DOMAIN,
    HEADER,
    MAX_BYTES,
)
from custom_components.garmin_menu.diagnostics import async_get_config_entry_diagnostics
from custom_components.garmin_menu.menu import read_menu

URL = "/api/garmin_menu"


class Manager(FlowManager):
    async def async_create_flow(self, handler_key, *, context=None, data=None):
        flow = GarminMenuConfigFlow()
        flow.init_step = context["source"]
        return flow

    async def async_finish_flow(self, flow, result):
        return result


class MenuTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "data" / "garmin" / DEFAULT_FILENAME
        self.path.parent.mkdir(parents=True)
        self.original = '{"title":"Hjem 🏡","items":[]}\n'.encode()
        self.path.write_bytes(self.original)
        self.entries = []
        app = web.Application()
        self.hass = SimpleNamespace(
            config=SimpleNamespace(config_dir=tmp.name),
            config_entries=Mock(),
            http=Mock(),
            async_add_executor_job=asyncio.to_thread,
            is_stopping=False,
        )
        self.hass.config_entries.async_loaded_entries.return_value = self.entries
        self.hass.http.register_view.side_effect = lambda v: v.register(
            self.hass, app, app.router
        )
        self.assertTrue(await async_setup(self.hass, {}))
        connector = TCPConnector(resolver=ThreadedResolver())
        self.client = TestClient(TestServer(app), connector=connector)
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)
        self.manager = self.hass.config_entries.flow = Manager(self.hass)
        self.hass.config_entries.async_entry_for_domain_unique_id.return_value = None
        self.entry, self.key = await self.create("Watch")
        self.headers = {HEADER: self.key}

    async def create(self, name, filename=DEFAULT_FILENAME):
        form = await self.manager.async_init(DOMAIN, context={"source": "user"})
        self.assertEqual(form["step_id"], "user")
        step = await self.manager.async_configure(
            form["flow_id"], {"name": name, CONF_FILENAME: filename}
        )
        key = step["description_placeholders"]["menu_key"]
        self.assertRegex(key, "^[0-9a-f]{32}$")
        result = await self.manager.async_configure(form["flow_id"], {})
        self.assertNotIn(key, str(result["data"]))
        entry = SimpleNamespace(data=result["data"], source="user", state="loaded")
        await async_setup_entry(self.hass, entry)
        self.entries.append(entry)
        return entry, key

    async def test_header_required_before_file_access(self):
        with patch("custom_components.garmin_menu.read_menu") as read:
            for headers in (
                {},
                {HEADER: ""},
                {HEADER: "0" * 32},
                {"Authorization": "Bearer other"},
                [(HEADER, self.key), (HEADER, self.key)],
            ):
                response = await self.client.get(URL + "?key=ignored", headers=headers)
                self.assertEqual(response.status, 401)
                self.assertEqual(await response.read(), b"")
                self.assertIn("no-store", response.headers["Cache-Control"])
            read.assert_not_called()

    async def test_fixed_source_and_fresh_bytes(self):
        for body in (self.original, b'{"items":[{"name":"new"}]}'):
            self.path.write_bytes(body)
            response = await self.client.get(
                URL + "?path=other.json", headers={HEADER.lower(): self.key}
            )
            self.assertEqual(response.status, 200)
            self.assertEqual(response.content_type, "application/json")
            self.assertIn("no-store", response.headers["Cache-Control"])
            self.assertEqual(await response.read(), body)
        self.assertEqual(
            (await self.client.post(URL, headers=self.headers)).status, 405
        )

    async def test_independent_keys_and_files(self):
        body = b'{"items":[]}'
        self.path.with_name("work.json").write_bytes(body)
        other, key = await self.create("Other", "work.json")
        _, shared = await self.create("Shared")
        for value, expected in (
            (key, body),
            (self.key, self.original),
            (shared, self.original),
        ):
            resp = await self.client.get(URL, headers={HEADER: value})
            self.assertEqual(await resp.read(), expected)
        self.entries.remove(other)
        self.assertEqual(
            (await self.client.get(URL, headers={HEADER: key})).status, 401
        )
        self.assertEqual((await self.client.get(URL, headers=self.headers)).status, 200)

    async def test_inflight_revocation(self):
        async def revoke(*args):
            self.entries.clear()
            return self.original

        self.hass.async_add_executor_job = revoke
        self.assertEqual((await self.client.get(URL, headers=self.headers)).status, 401)

    async def test_disabled_and_ambiguous_entries(self):
        self.entries.append(self.entry)
        for _ in range(2):
            self.assertEqual(
                (await self.client.get(URL, headers=self.headers)).status, 401
            )
            self.entries.clear()

    async def test_invalid_or_missing_source_fails_closed(self):
        public = self.root / "www" / "garmin" / DEFAULT_FILENAME
        public.parent.mkdir(parents=True)
        public.write_bytes(self.original)
        self.path.unlink()
        for content in (
            None,
            b"{",
            b"[]",
            b'{"items":1}',
            b"\xff",
            b'{"items":[NaN]}',
            self.original + b" " * MAX_BYTES,
        ):
            if content is not None:
                self.path.write_bytes(content)
            response = await self.client.get(URL, headers=self.headers)
            self.assertEqual(response.status, 503)
            self.assertEqual(await response.read(), b"")
        self.assertEqual(self.entry.runtime_data.responses, 0)

    async def test_private_basenames_only(self):
        for name in (
            "",
            "menu.txt",
            ".menu.json",
            "sub/file.json",
            "a..b.json",
            "../secret.json",
            "/tmp/file.json",
            "C:\\file.json",
            "a%2fb.json",
            "a\x00.json",
        ):
            with self.assertRaises(ValueError):
                read_menu(str(self.root), name)
        os.link(self.path, self.root / "hardlink")
        with self.assertRaises(ValueError):
            read_menu(str(self.root), DEFAULT_FILENAME)

    @unittest.skipIf(os.name == "nt", "Windows symlinks may require developer mode")
    async def test_symlinks_are_rejected(self):
        target = self.root / "elsewhere.json"
        self.path.rename(target)
        self.path.symlink_to(target)
        with self.assertRaises((OSError, ValueError)):
            read_menu(str(self.root), DEFAULT_FILENAME)
        self.path.unlink()
        target.rename(self.path)
        self.path.parent.rename(self.root / "elsewhere")
        self.path.parent.symlink_to(self.root / "elsewhere", target_is_directory=True)
        with self.assertRaises((OSError, ValueError)):
            read_menu(str(self.root), DEFAULT_FILENAME)

    async def test_reconfigure_and_rotation(self):
        flow = GarminMenuConfigFlow()
        flow.hass = self.hass
        flow.context = {"source": "reconfigure"}
        self.path.with_name("new.json").write_bytes(self.original)
        with (
            patch.object(flow, "_get_reconfigure_entry", return_value=self.entry),
            patch.object(flow, "async_update_reload_and_abort") as update,
        ):
            form = await flow.async_step_reconfigure({CONF_FILENAME: "unknown.json"})
            self.assertEqual(form["errors"], {CONF_FILENAME: "missing_menu"})
            update.assert_not_called()
            await flow.async_step_reconfigure({CONF_FILENAME: "new.json"})
            self.assertEqual(
                update.call_args.kwargs["data_updates"], {CONF_FILENAME: "new.json"}
            )
            self.entry.data.update(update.call_args.kwargs["data_updates"])
            update.reset_mock()
            form = await flow.async_step_reconfigure(
                {CONF_FILENAME: "new.json", CONF_ROTATE: True}
            )
            key = form["description_placeholders"]["menu_key"]
            update.assert_not_called()
            self.assertEqual(
                (await self.client.get(URL, headers=self.headers)).status, 200
            )
            await flow.async_step_replace({})
            self.entry.data = update.call_args.kwargs["data"]
        self.assertEqual((await self.client.get(URL, headers=self.headers)).status, 401)
        self.assertEqual(
            (await self.client.get(URL, headers={HEADER: key})).status, 200
        )

    async def test_diagnostics_minimal_and_per_entry(self):
        other, _ = await self.create("Second")
        await self.client.get(URL, headers=self.headers)
        await self.client.get(URL)
        report = await async_get_config_entry_diagnostics(self.hass, self.entry)
        self.assertEqual(set(report), {"responses_since_load", "last_served_utc"})
        self.assertEqual(report["responses_since_load"], 1)
        self.assertTrue(report["last_served_utc"].endswith("+00:00"))
        self.assertIsNone(other.runtime_data.last_served)
        await async_setup_entry(self.hass, self.entry)
        self.assertEqual(self.entry.runtime_data.responses, 0)

    async def test_migration_keeps_key_and_disables_public_source(self):
        digest = hashlib.sha256(self.key.encode()).hexdigest()
        for public in (True, False):
            old = SimpleNamespace(
                version=1, data={CONF_KEY_DIGEST: digest, "use_public_file": public}
            )
            self.assertTrue(await async_migrate_entry(self.hass, old))
            saved = self.hass.config_entries.async_update_entry.call_args.kwargs
            self.assertEqual(saved["version"], 2)
            self.assertEqual(saved["data"], self.entry.data)
        self.assertFalse(
            await async_migrate_entry(self.hass, SimpleNamespace(version=3))
        )

    async def test_expired_flow_and_retry(self):
        form = await self.manager.async_init(DOMAIN, context={"source": "user"})
        self.manager.async_abort(form["flow_id"])
        with self.assertRaises(UnknownFlow):
            await self.manager.async_configure(form["flow_id"], {})
        await self.create("Fresh")

    async def test_bad_setup_input_and_duplicate(self):
        form = await self.manager.async_init(DOMAIN, context={"source": "user"})
        for name, filename, error in (
            (" ", "menu.json", "invalid_name"),
            ("New", "../secret.json", "invalid_filename"),
            ("New", "no.json", "missing_menu"),
        ):
            result = await self.manager.async_configure(
                form["flow_id"], {"name": name, CONF_FILENAME: filename}
            )
            self.assertIn(error, result["errors"].values())
        self.hass.config_entries.async_entry_for_domain_unique_id.return_value = (
            self.entry
        )
        result = await self.manager.async_configure(
            form["flow_id"], {"name": "Watch", CONF_FILENAME: DEFAULT_FILENAME}
        )
        self.assertEqual(result["reason"], "already_configured")
