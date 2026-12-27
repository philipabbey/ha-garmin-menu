"""Configure independent watch keys and private menu files."""

from __future__ import annotations

import hashlib
import secrets
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.util import slugify

from .const import CONF_FILENAME, CONF_KEY_DIGEST, CONF_ROTATE, DEFAULT_FILENAME, DOMAIN
from .menu import read_menu, valid_filename


class GarminMenuConfigFlow(ConfigFlow, domain=DOMAIN):
    """Keep the secret in the current flow only until the user confirms it."""

    VERSION = 2
    _filename: str
    _name: str
    _key: str

    async def _validate_file(self, filename: str) -> str | None:
        if not valid_filename(filename):
            return "invalid_filename"
        try:
            await self.hass.async_add_executor_job(
                read_menu, self.hass.config.config_dir, filename
            )
        except FileNotFoundError:
            return "missing_menu"
        except (OSError, ValueError, RecursionError):
            return "invalid_menu"
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Assign a stable profile ID, allowing several keys for the same file."""
        errors = {}
        values = user_input or {}
        if user_input is not None:
            self._name = values[CONF_NAME].strip()
            self._filename = values[CONF_FILENAME]
            profile = slugify(self._name)
            if not profile or len(self._name) > 64:
                errors[CONF_NAME] = "invalid_name"
            elif error := await self._validate_file(self._filename):
                errors[CONF_FILENAME] = error
            else:
                await self.async_set_unique_id(profile)
                self._abort_if_unique_id_configured()
                self._key = secrets.token_hex(16)
                return await self.async_step_key()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_NAME, default=values.get(CONF_NAME, "Garmin Menu")
                    ): str,
                    vol.Required(
                        CONF_FILENAME,
                        default=values.get(CONF_FILENAME, DEFAULT_FILENAME),
                    ): str,
                }
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Switch files without rotating a key, or explicitly request a new key."""
        entry = self._get_reconfigure_entry()
        errors = {}
        filename = entry.data[CONF_FILENAME]
        if user_input is not None:
            filename = user_input[CONF_FILENAME]
            error = await self._validate_file(filename)
            if error:
                errors[CONF_FILENAME] = error
            elif user_input.get(CONF_ROTATE):
                self._filename = filename
                self._key = secrets.token_hex(16)
                return await self.async_step_replace()
            elif filename == entry.data[CONF_FILENAME]:
                return self.async_abort(reason="unchanged")
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_FILENAME: filename}
                )

        stats = getattr(entry, "runtime_data", None)
        last = stats.last_served if stats else None
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_FILENAME, default=filename): str,
                    vol.Optional(CONF_ROTATE, default=False): bool,
                }
            ),
            description_placeholders={
                "count": str(stats.responses if stats else 0),
                "last": last.strftime("%Y-%m-%d %H:%M:%S UTC") if last else "-",
            },
            errors=errors,
        )

    def _confirmed_data(self) -> dict[str, str]:
        return {
            CONF_FILENAME: self._filename,
            CONF_KEY_DIGEST: hashlib.sha256(self._key.encode("ascii")).hexdigest(),
        }

    async def async_step_key(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the new key before saving only its digest."""
        if user_input is not None:
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=self._name, data=self._confirmed_data()
            )
        return self.async_show_form(
            step_id="key",
            data_schema=vol.Schema({}),
            description_placeholders={"menu_key": self._key},
        )

    async def async_step_replace(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Keep the current credential valid until replacement is confirmed."""
        if user_input is not None:
            return self.async_update_reload_and_abort(
                self._get_reconfigure_entry(), data=self._confirmed_data()
            )
        return self.async_show_form(
            step_id="replace",
            data_schema=vol.Schema({}),
            description_placeholders={"menu_key": self._key},
        )
