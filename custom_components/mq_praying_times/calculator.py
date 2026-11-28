"""Pure Python Islamic prayer times calculator (Dr. Rinto Anugraha's method)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import math
from typing import Any

from hijridate import Gregorian

HIJRI_MONTH_NAMES_ID: dict[int, str] = {
    1: "Muharram",
    2: "Safar",
    3: "Rabiul Awal",
    4: "Rabiul Akhir",
    5: "Jumadil Awal",
    6: "Jumadil Akhir",
    7: "Rajab",
    8: "Sya'ban",
    9: "Ramadhan",
    10: "Syawal",
    11: "Dzulkaidah",
    12: "Dzulhijjah",
}


def _hour_angle_hours(
    altitude_rad: float, decl_rad: float, lat_rad: float
) -> float | None:
    """Calculate solar hour angle in hours, or None if altitude is unreachable."""
    denom = math.cos(decl_rad) * math.cos(lat_rad)
    if denom == 0:
        return None
    cos_ha = (math.sin(altitude_rad) - math.sin(decl_rad) * math.sin(lat_rad)) / denom
    if not -1.0 <= cos_ha <= 1.0:
        return None
    return (12 / math.pi) * math.acos(cos_ha)


def hours_to_time_parts(
    hour_float: float | None, round_up: bool = True
) -> tuple[int, int] | None:
    """Convert fractional hours into normalized (hour, minute) tuple."""
    if hour_float is None:
        return None

    hour_float = hour_float % 24
    hours = int(hour_float)
    raw_minutes = round((hour_float - hours) * 60, 6)
    if round_up:
        minutes = math.ceil(raw_minutes)
    else:
        minutes = math.floor(raw_minutes)

    if minutes >= 60:
        hours = (hours + 1) % 24
        minutes -= 60

    return hours, minutes


def format_prayer_time(hour_float: float | None, round_up: bool = True) -> str | None:
    """Convert fractional hours into normalized HH:MM format."""
    parts = hours_to_time_parts(hour_float, round_up=round_up)
    if parts is None:
        return None
    hours, minutes = parts
    return f"{hours:02d}:{minutes:02d}"


def _build_entry(
    hour_float: float | None, base_time: datetime, round_up: bool = True
) -> dict[str, Any]:
    """Build timestamp and formatted string for a single prayer time."""
    parts = hours_to_time_parts(hour_float, round_up=round_up)
    if parts is None:
        return {"timestamp": None, "formatted": None}
    hours, minutes = parts
    return {
        "timestamp": base_time.replace(
            hour=hours, minute=minutes, second=0, microsecond=0
        ),
        "formatted": f"{hours:02d}:{minutes:02d}",
    }


def calculate_prayer_schedule(
    zona: float,
    lintang: float,
    bujur: float,
    ketinggian: float,
    sudut_subuh: float,
    sudut_dhuha: float,
    sudut_isya: float,
    ikhtiyat_subuh: int,
    ikhtiyat_zuhur: int,
    ikhtiyat_ashar: int,
    ikhtiyat_maghrib: int,
    ikhtiyat_isya: int,
    ikhtiyat_syuruq: int,
    ikhtiyat_dhuha: int,
    current_time: datetime | None = None,
    mazhab_ashar: str = "shafii",
) -> dict[str, dict[str, Any]]:
    """Calculate prayer times returning timezone-aware datetimes and HH:MM strings."""
    if current_time is None:
        current_time = datetime.now(timezone(timedelta(hours=zona)))

    tgl = current_time.day
    bln = current_time.month
    thn = current_time.year

    if bln < 3:
        m_val = bln + 12
        y_val = thn - 1
    else:
        m_val = bln
        y_val = thn

    a_val = int(y_val / 100)
    b_val = (2 - a_val) + int(a_val / 4)
    julian_ut = (
        1720994.5
        + int(365.25 * y_val)
        + int(30.6001 * (m_val + 1))
        + b_val
        + tgl
        + 12 / 24
    )
    julian_lt = julian_ut - zona / 24
    sudut_tgl = 2 * math.pi * (julian_lt - 2451545) / 365.25
    u_val = (julian_lt - 2451545) / 36525
    l0 = (280.46607 + 36000.7698 * u_val) * math.pi / 180
    deklinasi = (
        0.37877
        + 23.264 * math.sin((57.297 * sudut_tgl - 79.547) * math.pi / 180)
        + 0.3812 * math.sin((2 * 57.297 * sudut_tgl - 82.682) * math.pi / 180)
        + 0.17132 * math.sin((3 * 57.297 * sudut_tgl - 59.722) * math.pi / 180)
    )
    eq_of_time = (
        -1 * (1789 + 237 * u_val) * math.sin(l0)
        - (7146 - 62 * u_val) * math.cos(l0)
        + (9934 - 14 * u_val) * math.sin(2 * l0)
        - (29 + 5 * u_val) * math.cos(2 * l0)
        + (74 + 10 * u_val) * math.sin(3 * l0)
        + (320 - 4 * u_val) * math.cos(3 * l0)
        - 212 * math.sin(4 * l0)
    ) / 1000

    deklinasi_rad = deklinasi * math.pi / 180
    lintang_rad = lintang * math.pi / 180
    transit_m = 12 + zona - bujur / 15 - eq_of_time / 60

    elev = max(0, ketinggian)
    horizon_alt_rad = (-0.8333 - 0.0347 * (elev ** 0.5)) * math.pi / 180

    ha_horizon = _hour_angle_hours(horizon_alt_rad, deklinasi_rad, lintang_rad)
    terbit = transit_m - ha_horizon if ha_horizon is not None else None
    maghrib = (
        ikhtiyat_maghrib / 60 + transit_m + ha_horizon
        if ha_horizon is not None
        else None
    )

    ha_subuh = _hour_angle_hours(
        -1 * sudut_subuh * math.pi / 180, deklinasi_rad, lintang_rad
    )
    subuh = (
        ikhtiyat_subuh / 60 + transit_m - ha_subuh
        if ha_subuh is not None
        else None
    )

    ha_dhuha = _hour_angle_hours(
        sudut_dhuha * math.pi / 180, deklinasi_rad, lintang_rad
    )
    dhuha = (
        ikhtiyat_dhuha / 60 + transit_m - ha_dhuha
        if ha_dhuha is not None
        else None
    )

    zuhur = ikhtiyat_zuhur / 60 + transit_m

    shadow_factor = 2 if mazhab_ashar == "hanafi" else 1
    ashar_alt_rad = math.atan(
        1 / (shadow_factor + math.tan(abs(lintang_rad - deklinasi_rad)))
    )
    ha_ashar = _hour_angle_hours(ashar_alt_rad, deklinasi_rad, lintang_rad)
    ashar = (
        ikhtiyat_ashar / 60 + transit_m + ha_ashar
        if ha_ashar is not None
        else None
    )

    ha_isya = _hour_angle_hours(
        -1 * sudut_isya * math.pi / 180, deklinasi_rad, lintang_rad
    )
    isya = (
        ikhtiyat_isya / 60 + transit_m + ha_isya
        if ha_isya is not None
        else None
    )

    imsak = subuh - 10 / 60 if subuh is not None else None
    syuruq = terbit + ikhtiyat_syuruq / 60 if terbit is not None else None
    last_third = (
        subuh - (subuh + (24 - maghrib)) / 3
        if subuh is not None and maghrib is not None
        else None
    )

    return {
        "subuh": _build_entry(subuh, current_time),
        "syuruq": _build_entry(syuruq, current_time, round_up=False),
        "dhuha": _build_entry(dhuha, current_time),
        "zuhur": _build_entry(zuhur, current_time),
        "ashar": _build_entry(ashar, current_time),
        "maghrib": _build_entry(maghrib, current_time),
        "isya": _build_entry(isya, current_time),
        "imsak": _build_entry(imsak, current_time),
        "last_third": _build_entry(last_third, current_time),
    }


def calculate_prayer_times(
    zona: float,
    lintang: float,
    bujur: float,
    ketinggian: float,
    sudut_subuh: float,
    sudut_dhuha: float,
    sudut_isya: float,
    ikhtiyat_subuh: int,
    ikhtiyat_zuhur: int,
    ikhtiyat_ashar: int,
    ikhtiyat_maghrib: int,
    ikhtiyat_isya: int,
    ikhtiyat_syuruq: int,
    ikhtiyat_dhuha: int,
    current_time: datetime | None = None,
    mazhab_ashar: str = "shafii",
) -> dict[str, str | None]:
    """Calculate prayer times returning formatted HH:MM strings."""
    schedule = calculate_prayer_schedule(
        zona,
        lintang,
        bujur,
        ketinggian,
        sudut_subuh,
        sudut_dhuha,
        sudut_isya,
        ikhtiyat_subuh,
        ikhtiyat_zuhur,
        ikhtiyat_ashar,
        ikhtiyat_maghrib,
        ikhtiyat_isya,
        ikhtiyat_syuruq,
        ikhtiyat_dhuha,
        current_time=current_time,
        mazhab_ashar=mazhab_ashar,
    )
    return {key: entry["formatted"] for key, entry in schedule.items()}


def calculate_hijri_date(
    current_date: date,
    maghrib_time: datetime | None,
    current_time: datetime,
    hijri_offset: int = 0,
) -> dict[str, Any]:
    """Convert local Gregorian date to Hijri date, advancing at Maghrib.

    In the Islamic calendar, a new day begins at sunset (Maghrib). If
    ``current_time`` is at or after ``maghrib_time``, the base Gregorian date
    is shifted by +1 day before applying ``hijri_offset`` and converting via
    Umm al-Qura.
    """
    base_date = current_date.date() if isinstance(current_date, datetime) else current_date
    if maghrib_time is not None and current_time >= maghrib_time:
        base_date += timedelta(days=1)
    if hijri_offset:
        base_date += timedelta(days=hijri_offset)

    hijri = Gregorian(base_date.year, base_date.month, base_date.day).to_hijri()
    month_name_en = hijri.month_name()
    month_name_id = HIJRI_MONTH_NAMES_ID.get(hijri.month, month_name_en)

    return {
        "day": hijri.day,
        "month": hijri.month,
        "year": hijri.year,
        "month_name_en": month_name_en,
        "month_name_id": month_name_id,
        "formatted": f"{hijri.day} {month_name_en} {hijri.year} AH",
        "formatted_en": f"{hijri.day} {month_name_en} {hijri.year} AH",
        "formatted_id": f"{hijri.day} {month_name_id} {hijri.year} H",
        "offset": hijri_offset,
    }
