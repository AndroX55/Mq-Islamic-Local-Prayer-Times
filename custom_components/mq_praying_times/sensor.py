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

from .const import (
    DEFAULT_HIJRI_LANGUAGE,
    DOMAIN,
    HIJRI_ICON,
    HIJRI_LANG_EN,
    HIJRI_LANG_ID,
    HIJRI_SENSOR_KEY,
    HIJRI_UNIQUE_ID,
)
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


def _build_device_info(config_entry: ConfigEntry) -> DeviceInfo:
    """Build shared DeviceInfo for all sensors in this integration."""
    return DeviceInfo(
        identifiers={(DOMAIN, config_entry.entry_id)},
        name="Mq Islamic Local Prayer Times",
        manufacturer="Mq",
        model="Local Prayer Times",
        entry_type=DeviceEntryType.SERVICE,
    )


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up prayer time sensors based on a config entry."""
    coordinator: PrayerTimesCoordinator = hass.data[DOMAIN][config_entry.entry_id]

    sensors: list[SensorEntity] = [
        PrayerTimeSensor(coordinator, config_entry, key, name)
        for key, name in PRAYER_SENSORS
    ]
    sensors.append(HijriDateSensor(coordinator, config_entry))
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
        self._attr_device_info = _build_device_info(config_entry)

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


class HijriDateSensor(CoordinatorEntity[PrayerTimesCoordinator], SensorEntity):
    """Representation of the Hijri Date Sensor."""

    _attr_icon = HIJRI_ICON

    def __init__(
        self,
        coordinator: PrayerTimesCoordinator,
        config_entry: ConfigEntry,
    ) -> None:
        """Initialize the Hijri date sensor."""
        super().__init__(coordinator)
        self._attr_name = "Hijri Date"
        self._attr_unique_id = HIJRI_UNIQUE_ID
        self._attr_device_info = _build_device_info(config_entry)

    @property
    def native_value(self) -> str | None:
        """Return the formatted Hijri date based on configured or HA language."""
        if not self.coordinator.data:
            return None
        entry = self.coordinator.data.get(HIJRI_SENSOR_KEY)
        if not entry:
            return None
        hijri_lang = self.coordinator.config_entry.data.get(
            "hijri_language", DEFAULT_HIJRI_LANGUAGE
        )
        if hijri_lang == HIJRI_LANG_ID:
            return entry["formatted_id"]
        if hijri_lang == HIJRI_LANG_EN:
            return entry["formatted_en"]
        lang = (self.hass.config.language or "en").lower() if self.hass else "en"
        if lang == "id" or lang.startswith("id-"):
            return entry["formatted_id"]
        return entry["formatted_en"]

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return Hijri date numeric and localized details as attributes."""
        if not self.coordinator.data:
            return None
        entry = self.coordinator.data.get(HIJRI_SENSOR_KEY)
        if not entry:
            return None
        return {
            "day": entry["day"],
            "month": entry["month"],
            "month_name_en": entry["month_name_en"],
            "month_name_id": entry["month_name_id"],
            "year": entry["year"],
            "offset": entry["offset"],
        }
