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
