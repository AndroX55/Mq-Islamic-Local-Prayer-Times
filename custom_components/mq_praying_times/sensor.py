"""Sensor platform for Mq Islamic Local Prayer Times."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PrayerTimesCoordinator

PRAYER_SENSORS: tuple[tuple[str, str], ...] = (
    ("subuh", "Subuh"),
    ("dhuha", "Dhuha"),
    ("zuhur", "Zuhur"),
    ("ashar", "Ashar"),
    ("maghrib", "Maghrib"),
    ("isya", "Isya"),
    ("imsak", "Imsak"),
    ("syuruq", "Syuruq"),
    ("last_third", "Last Third"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up prayer time sensors based on a config entry."""
    coordinator: PrayerTimesCoordinator = hass.data[DOMAIN][config_entry.entry_id]

    sensors = [
        PrayerTimeSensor(coordinator, config_entry, key, name)
        for key, name in PRAYER_SENSORS
    ]
    async_add_entities(sensors)


class PrayerTimeSensor(CoordinatorEntity[PrayerTimesCoordinator], SensorEntity):
    """Representation of a Prayer Time Sensor."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:mosque-outline"

    def __init__(
        self,
        coordinator: PrayerTimesCoordinator,
        config_entry: ConfigEntry,
        prayer_key: str,
        prayer_name: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._prayer_key = prayer_key
        self._attr_name = prayer_name
        self._attr_unique_id = f"mq_prayer_times_{prayer_name}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, config_entry.entry_id)},
            name="Mq Islamic Local Prayer Times",
            manufacturer="Mq",
            model="Local Prayer Times",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> datetime | None:
        """Return the prayer time as a timezone-aware datetime."""
        if not self.coordinator.data:
            return None
        entry = self.coordinator.data.get(self._prayer_key)
        return entry["timestamp"] if entry else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return formatted HH:MM time as an extra attribute."""
        if not self.coordinator.data:
            return None
        entry = self.coordinator.data.get(self._prayer_key)
        if not entry:
            return None
        return {"formatted_time": entry["formatted"]}
