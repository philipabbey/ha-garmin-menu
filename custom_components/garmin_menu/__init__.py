"""Serve private Garmin watch menus with separate read-only keys."""

from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import dataclass
from datetime import datetime
from http import HTTPStatus

from aiohttp import web
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.http import HomeAssistantView
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .const import CONF_FILENAME, CONF_KEY_DIGEST, DEFAULT_FILENAME, DOMAIN, HEADER
from .menu import read_menu

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_HEADERS = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


@dataclass
class MenuStats:
    """Keep only successful response metadata for this load of the entry."""

    last_served: datetime | None = None
    responses: int = 0


type MenuEntry = ConfigEntry[MenuStats]


def _authorized_entry(hass: HomeAssistant, request: web.Request) -> MenuEntry | None:
    """Reject missing, duplicate and ambiguous credentials before disk access."""
    keys = request.headers.getall(HEADER, [])
    if len(keys) != 1 or not re.fullmatch(r"[0-9a-f]{32}", keys[0]):
        return None
    digest = hashlib.sha256(keys[0].encode("ascii")).hexdigest()
    matches = [
        entry
        for entry in hass.config_entries.async_loaded_entries(DOMAIN)
        if hmac.compare_digest(digest, entry.data[CONF_KEY_DIGEST])
    ]
    return matches[0] if len(matches) == 1 else None


class GarminMenuView(HomeAssistantView):
    """Authenticate every request with the menu key, including HA sessions."""

    url = "/api/garmin_menu"
    name = "api:garmin_menu"
    # Garmin omits the HA bearer token for menu GETs. Enforce our own key below.
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    async def get(self, request: web.Request) -> web.Response:
        """Serve the file selected by the key. Request parameters cannot select it."""
        entry = _authorized_entry(self.hass, request)
        if entry is None:
            return web.Response(status=HTTPStatus.UNAUTHORIZED, headers=_HEADERS)

        stats = entry.runtime_data
        filename = entry.data[CONF_FILENAME]
        try:
            body = await self.hass.async_add_executor_job(
                read_menu, self.hass.config.config_dir, filename
            )
        except (OSError, ValueError, RecursionError):
            return web.Response(status=HTTPStatus.SERVICE_UNAVAILABLE, headers=_HEADERS)

        # A concurrent unload, file switch or rotation invalidates the response.
        if (
            _authorized_entry(self.hass, request) is not entry
            or entry.runtime_data is not stats
            or entry.data[CONF_FILENAME] != filename
        ):
            return web.Response(status=HTTPStatus.UNAUTHORIZED, headers=_HEADERS)
        stats.last_served = dt_util.utcnow()
        stats.responses += 1
        return web.Response(
            body=body, content_type="application/json", headers=_HEADERS
        )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register one view for all entries, including future reloads."""
    hass.http.register_view(GarminMenuView(hass))
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: MenuEntry) -> bool:
    """Keep the original entry identity and digest. Never read or move www files."""
    if entry.version == 1:
        hass.config_entries.async_update_entry(
            entry,
            data={
                CONF_FILENAME: DEFAULT_FILENAME,
                CONF_KEY_DIGEST: entry.data[CONF_KEY_DIGEST],
            },
            version=2,
            minor_version=1,
        )
        return True
    return entry.version == 2


async def async_setup_entry(hass: HomeAssistant, entry: MenuEntry) -> bool:
    """Start an empty set of counters for this key."""
    entry.runtime_data = MenuStats()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MenuEntry) -> bool:
    """Unloaded entries no longer authorize requests."""
    return True
