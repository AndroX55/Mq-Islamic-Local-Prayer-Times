"""Constants for Mq Islamic Local Prayer Times."""

DOMAIN = "mq_praying_times"
SIGNAL_CONFIG_UPDATED = "mq_praying_times_config_updated"

MAZHAB_SHAFII = "shafii"
MAZHAB_HANAFI = "hanafi"
DEFAULT_MAZHAB_ASHAR = MAZHAB_SHAFII

MAZHAB_OPTIONS: dict[str, str] = {
    MAZHAB_SHAFII: "Syafi'i / Jumhur (1x)",
    MAZHAB_HANAFI: "Hanafi (2x)",
}

DEFAULT_HIJRI_OFFSET = 0
MIN_HIJRI_OFFSET = -2
MAX_HIJRI_OFFSET = 2

HIJRI_SENSOR_KEY = "hijri_date"
HIJRI_UNIQUE_ID = "mq_prayer_times_hijri_date"
HIJRI_ICON = "mdi:calendar-star"
