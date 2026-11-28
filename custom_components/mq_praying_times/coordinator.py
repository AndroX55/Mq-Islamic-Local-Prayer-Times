"""DataUpdateCoordinator for Mq Islamic Local Prayer Times."""

from __future__ import annotations

from datetime import datetime
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .calculator import calculate_hijri_date, calculate_prayer_schedule
from .const import (
    DEFAULT_HIJRI_OFFSET,
    DEFAULT_MAZHAB_ASHAR,
    DOMAIN,
    HIJRI_SENSOR_KEY,
)

_LOGGER = logging.getLogger(__name__)


class PrayerTimesCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Coordinator to compute daily prayer times once per day or on config change."""

    def __init__(self, hass: HomeAssistant, config_entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=None,
        )
        self.config_entry = config_entry
        self._unsub_maghrib: CALLBACK_TYPE | None = None

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        """Calculate prayer times and Hijri date for the current local date."""
        cfg = self.config_entry.data
        current_time = dt_util.now()

        schedule = await self.hass.async_add_executor_job(
            calculate_prayer_schedule,
            cfg.get("zona"),
            cfg.get("lintang"),
            cfg.get("bujur"),
            cfg.get("ketinggian"),
            cfg.get("sudut_subuh"),
            cfg.get("sudut_dhuha"),
            cfg.get("sudut_isya"),
            cfg.get("ikhtiyat_subuh"),
            cfg.get("ikhtiyat_zuhur"),
            cfg.get("ikhtiyat_ashar"),
            cfg.get("ikhtiyat_maghrib"),
            cfg.get("ikhtiyat_isya"),
            cfg.get("ikhtiyat_syuruq"),
            cfg.get("ikhtiyat_dhuha"),
            current_time,
            cfg.get("mazhab_ashar", DEFAULT_MAZHAB_ASHAR),
        )

        maghrib_time = schedule.get("maghrib", {}).get("timestamp")
        hijri_offset = int(cfg.get("hijri_offset", DEFAULT_HIJRI_OFFSET))
        schedule[HIJRI_SENSOR_KEY] = await self.hass.async_add_executor_job(
            calculate_hijri_date,
            current_time.date(),
            maghrib_time,
            current_time,
            hijri_offset,
        )

        self._schedule_maghrib_refresh(maghrib_time, current_time)
        return schedule

    @callback
    def _schedule_maghrib_refresh(
        self, maghrib_time: datetime | None, current_time: datetime
    ) -> None:
        """Schedule a one-shot refresh at today's Maghrib for Hijri date rollover."""
        self.async_cleanup()
        if maghrib_time is not None and maghrib_time > current_time:
            self._unsub_maghrib = async_track_point_in_time(
                self.hass,
                self._async_handle_maghrib,
                maghrib_time,
            )

    @callback
    def async_cleanup(self) -> None:
        """Cancel any scheduled Maghrib refresh listener."""
        if self._unsub_maghrib is not None:
            self._unsub_maghrib()
            self._unsub_maghrib = None

    @callback
    def _async_handle_maghrib(self, _now: datetime) -> None:
        """Refresh data at Maghrib so the Hijri date advances."""
        self._unsub_maghrib = None
        self.hass.async_create_task(self.async_request_refresh())

    @callback
    def async_handle_midnight(self, _now) -> None:
        """Refresh prayer times at midnight."""
        self.hass.async_create_task(self.async_request_refresh())

    @callback
    def async_handle_config_update(self, _new_config: dict[str, Any]) -> None:
        """Refresh prayer times when integration options are updated."""
        self.hass.async_create_task(self.async_request_refresh())
