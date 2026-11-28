"""The Mq Islamic Local Prayer Times integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_time_change

from .const import DOMAIN, SIGNAL_CONFIG_UPDATED
from .coordinator import PrayerTimesCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Mq Prayer Times from a config entry."""
    coordinator = PrayerTimesCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    entry.async_on_unload(coordinator.async_cleanup)
    entry.async_on_unload(
        async_track_time_change(
            hass,
            coordinator.async_handle_midnight,
            hour=0,
            minute=0,
            second=0,
        )
    )
    entry.async_on_unload(
        async_dispatcher_connect(
            hass,
            SIGNAL_CONFIG_UPDATED,
            coordinator.async_handle_config_update,
        )
    )

    # Wait for the platform to be forwarded. Fire-and-forget tasks break
    # reloads: the platform registration outlives the entry and the next
    # setup fails with "Config entry ... has already been setup!".
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry and its platforms."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unload_ok
