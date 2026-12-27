"""Provide a minimal, credential-free diagnostic report."""

from homeassistant.core import HomeAssistant

from . import MenuEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: MenuEntry
) -> dict[str, int | str | None]:
    """Omit the menu, name, filename, credentials, addresses and request headers."""
    stats = entry.runtime_data
    return {
        "last_served_utc": stats.last_served.isoformat() if stats.last_served else None,
        "responses_since_load": stats.responses,
    }
