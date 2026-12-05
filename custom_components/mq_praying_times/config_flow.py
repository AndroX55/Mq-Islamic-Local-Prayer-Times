"""Config and options flow for Mq Islamic Local Prayer Times."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util import dt as dt_util

from .const import (
    DEFAULT_HIJRI_LANGUAGE,
    DEFAULT_HIJRI_OFFSET,
    DEFAULT_MAZHAB_ASHAR,
    DOMAIN,
    HIJRI_LANGUAGE_OPTIONS,
    MAX_HIJRI_OFFSET,
    MAZHAB_OPTIONS,
    MIN_HIJRI_OFFSET,
    SIGNAL_CONFIG_UPDATED,
)


def _get_default_timezone_offset() -> float:
    """Return the Home Assistant local UTC offset in hours."""
    now = dt_util.now()
    offset = now.utcoffset()
    if offset is None:
        return 7.0
    return round(offset.total_seconds() / 3600, 2)


def _get_default_config(hass: HomeAssistant) -> dict[str, Any]:
    """Build default configuration using Home Assistant location settings."""
    lat = hass.config.latitude if hass.config.latitude is not None else 4.100334965549301
    lon = hass.config.longitude if hass.config.longitude is not None else 98.22080543267793
    elev = hass.config.elevation if hass.config.elevation is not None else 0
    return {
        "zona": _get_default_timezone_offset(),
        "lintang": float(lat),
        "bujur": float(lon),
        "ketinggian": max(0, int(elev)),
        "sudut_subuh": 20.0,
        "sudut_dhuha": 5.0,
        "sudut_isya": 18.0,
        "mazhab_ashar": DEFAULT_MAZHAB_ASHAR,
        "ikhtiyat_subuh": 2,
        "ikhtiyat_zuhur": 3,
        "ikhtiyat_ashar": 2,
        "ikhtiyat_maghrib": 2,
        "ikhtiyat_isya": 2,
        "ikhtiyat_syuruq": -2,
        "ikhtiyat_dhuha": 2,
        "hijri_offset": DEFAULT_HIJRI_OFFSET,
        "hijri_language": DEFAULT_HIJRI_LANGUAGE,
    }


def _build_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Build config/options schema with provided defaults."""
    return vol.Schema(
        {
            vol.Required("zona", default=defaults.get("zona", 7.0)): vol.Coerce(
                float
            ),
            vol.Required(
                "lintang", default=defaults.get("lintang", 4.100334965549301)
            ): vol.Coerce(float),
            vol.Required(
                "bujur", default=defaults.get("bujur", 98.22080543267793)
            ): vol.Coerce(float),
            vol.Required(
                "ketinggian", default=defaults.get("ketinggian", 0)
            ): vol.Coerce(int),
            vol.Required(
                "sudut_subuh", default=defaults.get("sudut_subuh", 20.0)
            ): vol.Coerce(float),
            vol.Required(
                "sudut_dhuha", default=defaults.get("sudut_dhuha", 5.0)
            ): vol.Coerce(float),
            vol.Required(
                "sudut_isya", default=defaults.get("sudut_isya", 18.0)
            ): vol.Coerce(float),
            vol.Required(
                "mazhab_ashar",
                default=defaults.get("mazhab_ashar", DEFAULT_MAZHAB_ASHAR),
            ): vol.In(MAZHAB_OPTIONS),
            vol.Required(
                "ikhtiyat_subuh", default=defaults.get("ikhtiyat_subuh", 2)
            ): vol.Coerce(int),
            vol.Required(
                "ikhtiyat_zuhur", default=defaults.get("ikhtiyat_zuhur", 3)
            ): vol.Coerce(int),
            vol.Required(
                "ikhtiyat_ashar", default=defaults.get("ikhtiyat_ashar", 2)
            ): vol.Coerce(int),
            vol.Required(
                "ikhtiyat_maghrib", default=defaults.get("ikhtiyat_maghrib", 2)
            ): vol.Coerce(int),
            vol.Required(
                "ikhtiyat_isya", default=defaults.get("ikhtiyat_isya", 2)
            ): vol.Coerce(int),
            vol.Required(
                "ikhtiyat_syuruq", default=defaults.get("ikhtiyat_syuruq", -2)
            ): vol.Coerce(int),
            vol.Required(
                "ikhtiyat_dhuha", default=defaults.get("ikhtiyat_dhuha", 2)
            ): vol.Coerce(int),
            vol.Optional(
                "hijri_offset",
                default=defaults.get("hijri_offset", DEFAULT_HIJRI_OFFSET),
            ): vol.Coerce(int),
            vol.Optional(
                "hijri_language",
                default=defaults.get("hijri_language", DEFAULT_HIJRI_LANGUAGE),
            ): vol.In(HIJRI_LANGUAGE_OPTIONS),
        }
    )


def _validate_user_input(user_input: dict[str, Any]) -> dict[str, str]:
    """Validate user configuration values."""
    errors: dict[str, str] = {}
    if not -90 <= user_input["lintang"] <= 90:
        errors["lintang"] = "invalid_latitude"
    if not -180 <= user_input["bujur"] <= 180:
        errors["bujur"] = "invalid_longitude"
    if not -12 <= user_input["zona"] <= 14:
        errors["zona"] = "invalid_timezone"
    if user_input["ketinggian"] < 0:
        errors["ketinggian"] = "invalid_elevation"
    for angle_key in ("sudut_subuh", "sudut_dhuha", "sudut_isya"):
        if not 0 < user_input[angle_key] <= 30:
            errors[angle_key] = "invalid_angle"
    hijri_offset = user_input.get("hijri_offset", DEFAULT_HIJRI_OFFSET)
    if not MIN_HIJRI_OFFSET <= hijri_offset <= MAX_HIJRI_OFFSET:
        errors["hijri_offset"] = "invalid_hijri_offset"
    return errors


class MQPrayingTimesConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Mq Islamic Local Prayer Times."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Handle the initial step."""
        existing_entry = next(
            (
                entry
                for entry in self._async_current_entries()
                if entry.domain == DOMAIN
            ),
            None,
        )

        if existing_entry:
            return self.async_abort(reason="single_instance_allowed")

        errors: dict[str, str] = {}

        if user_input is not None:
            errors = _validate_user_input(user_input)
            if not errors:
                return self.async_create_entry(
                    title="Mq Prayer Times", data=user_input
                )

        defaults = (
            user_input if user_input is not None else _get_default_config(self.hass)
        )
        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema(defaults),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Return the options flow handler."""
        return MQPrayingTimesOptionsFlowHandler()


class MQPrayingTimesOptionsFlowHandler(config_entries.OptionsFlow):
    """Handle options flow for Mq Islamic Local Prayer Times."""

    async def async_step_init(self, user_input=None):
        """Initialize the options flow."""
        return await self.async_step_options()

    async def async_step_options(self, user_input=None):
        """Manage the options."""
        errors: dict[str, str] = {}
        current_config = dict(self.config_entry.data)

        if user_input is not None:
            errors = _validate_user_input(user_input)
            if not errors:
                updated_data = {**current_config, **user_input}
                self.hass.config_entries.async_update_entry(
                    self.config_entry, data=updated_data
                )
                async_dispatcher_send(
                    self.hass, SIGNAL_CONFIG_UPDATED, updated_data
                )
                return self.async_abort(reason="configuration_updated")

        defaults = (
            {**current_config, **user_input}
            if user_input is not None
            else current_config
        )
        return self.async_show_form(
            step_id="options",
            data_schema=_build_schema(defaults),
            errors=errors,
        )
