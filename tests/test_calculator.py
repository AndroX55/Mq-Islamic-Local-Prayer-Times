"""Unit tests for Mq Islamic Local Prayer Times calculator."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import importlib.util
from pathlib import Path
import sys
import types
import unittest

try:
    import hijridate  # noqa: F401
except ModuleNotFoundError:
    # Minimal fallback stub when hijridate is not installed in the host Python.
    # Calibrated to Umm al-Qura 2026-11-21 == 1448-06-11 (Jumada al-Akhirah).
    _hijridate_stub = types.ModuleType("hijridate")

    class _StubHijri:
        def __init__(self, year: int, month: int, day: int) -> None:
            self.year = year
            self.month = month
            self.day = day

        def month_name(self) -> str:
            return "Jumada al-Akhirah"

    class _StubGregorian:
        def __init__(self, year: int, month: int, day: int) -> None:
            self._date = date(year, month, day)

        def to_hijri(self) -> _StubHijri:
            delta_days = (self._date - date(2026, 11, 21)).days
            return _StubHijri(1448, 6, 11 + delta_days)

    _hijridate_stub.Gregorian = _StubGregorian  # type: ignore[attr-defined]
    sys.modules["hijridate"] = _hijridate_stub

CALC_PATH = (
    Path(__file__).resolve().parent.parent
    / "custom_components"
    / "mq_praying_times"
    / "calculator.py"
)
SPEC = importlib.util.spec_from_file_location("calculator", CALC_PATH)
calc = importlib.util.module_from_spec(SPEC)
assert SPEC is not None and SPEC.loader is not None
SPEC.loader.exec_module(calc)


class TestPrayerTimesCalculator(unittest.TestCase):
    """Test suite for pure-Python prayer times calculation."""

    def test_jakarta_equinox_schedule_and_timestamps(self) -> None:
        tz_wib = timezone(timedelta(hours=7))
        dt_now = datetime(2026, 3, 20, 8, 0, tzinfo=tz_wib)
        schedule = calc.calculate_prayer_schedule(
            7.0, -6.2088, 106.8456, 10, 20, 5, 18, 2, 3, 2, 2, 2, -2, 2, dt_now
        )
        self.assertEqual(len(schedule), 9)
        expected_formatted = {
            "subuh": "04:42",
            "syuruq": "05:54",
            "dhuha": "06:23",
            "zuhur": "12:04",
            "ashar": "15:13",
            "maghrib": "18:06",
            "isya": "19:15",
            "imsak": "04:32",
            "last_third": "01:10",
        }
        for key, expected_str in expected_formatted.items():
            entry = schedule[key]
            self.assertEqual(entry["formatted"], expected_str)
            self.assertIsInstance(entry["timestamp"], datetime)
            self.assertEqual(entry["timestamp"].tzinfo, tz_wib)
            self.assertEqual(entry["timestamp"].strftime("%H:%M"), expected_str)

    def test_january_february_and_leap_year(self) -> None:
        tz_wib = timezone(timedelta(hours=7))
        jan = calc.calculate_prayer_times(
            7.0,
            -6.2088,
            106.8456,
            10,
            20,
            5,
            18,
            2,
            3,
            2,
            2,
            2,
            -2,
            2,
            datetime(2026, 1, 15, tzinfo=tz_wib),
        )
        leap = calc.calculate_prayer_times(
            7.0,
            -6.2088,
            106.8456,
            10,
            20,
            5,
            18,
            2,
            3,
            2,
            2,
            2,
            -2,
            2,
            datetime(2024, 2, 29, tzinfo=tz_wib),
        )
        self.assertEqual(jan["zuhur"], "12:05")
        self.assertIsNotNone(leap["subuh"])
        self.assertIsNotNone(leap["maghrib"])

    def test_elevation_zero_positive_and_negative(self) -> None:
        tz_wib = timezone(timedelta(hours=7))
        dt = datetime(2026, 3, 20, tzinfo=tz_wib)
        sea = calc.calculate_prayer_times(
            7.0, -6.2088, 106.8456, 0, 20, 5, 18, 0, 0, 0, 0, 0, 0, 0, dt
        )
        high = calc.calculate_prayer_times(
            7.0, -6.2088, 106.8456, 2000, 20, 5, 18, 0, 0, 0, 0, 0, 0, 0, dt
        )
        neg = calc.calculate_prayer_times(
            7.0, -6.2088, 106.8456, -50, 20, 5, 18, 0, 0, 0, 0, 0, 0, 0, dt
        )
        self.assertEqual(sea, neg)
        self.assertLessEqual(high["syuruq"], sea["syuruq"])
        self.assertGreaterEqual(high["maghrib"], sea["maghrib"])

    def test_rounding_and_midnight_normalization(self) -> None:
        self.assertIsNone(calc.format_prayer_time(None))
        self.assertEqual(calc.format_prayer_time(5.001, round_up=True), "05:01")
        self.assertEqual(calc.format_prayer_time(5.016, round_up=False), "05:00")
        self.assertEqual(calc.format_prayer_time(-0.25), "23:45")
        self.assertEqual(calc.format_prayer_time(24.1), "00:06")
        self.assertEqual(calc.format_prayer_time(23.999), "00:00")

    def test_mazhab_shafii_vs_hanafi(self) -> None:
        tz_wib = timezone(timedelta(hours=7))
        dt = datetime(2026, 3, 20, tzinfo=tz_wib)
        shafii = calc.calculate_prayer_times(
            7.0, -6.2088, 106.8456, 10, 20, 5, 18, 2, 3, 2, 2, 2, -2, 2, dt, "shafii"
        )
        hanafi = calc.calculate_prayer_times(
            7.0, -6.2088, 106.8456, 10, 20, 5, 18, 2, 3, 2, 2, 2, -2, 2, dt, "hanafi"
        )
        self.assertLess(shafii["ashar"], hanafi["ashar"])
        self.assertEqual(shafii["zuhur"], hanafi["zuhur"])
        self.assertEqual(shafii["maghrib"], hanafi["maghrib"])

    def test_decimal_timezone_india(self) -> None:
        tz_ist = timezone(timedelta(hours=5.5))
        dt = datetime(2026, 3, 20, tzinfo=tz_ist)
        delhi = calc.calculate_prayer_times(
            5.5, 28.6139, 77.2090, 216, 18, 5, 18, 0, 0, 0, 0, 0, 0, 0, dt, "hanafi"
        )
        self.assertEqual(delhi["zuhur"], "12:29")
        self.assertEqual(delhi["maghrib"], "18:35")

    def test_high_latitude_does_not_raise(self) -> None:
        tz_eet = timezone(timedelta(hours=2))
        dt = datetime(2026, 6, 21, tzinfo=tz_eet)
        high_lat = calc.calculate_prayer_times(
            2.0, 65.0, 25.0, 10, 18, 5, 18, 2, 3, 2, 2, 2, -2, 2, dt
        )
        self.assertIsNone(high_lat["subuh"])
        self.assertIsNone(high_lat["isya"])
        self.assertIsNone(high_lat["imsak"])
        self.assertIsNone(high_lat["last_third"])
        self.assertIsNotNone(high_lat["zuhur"])

    def test_hijri_date_before_and_after_maghrib(self) -> None:
        tz_wib = timezone(timedelta(hours=7))
        today = date(2026, 11, 28)
        maghrib = datetime(2026, 11, 28, 17, 50, tzinfo=tz_wib)

        before = calc.calculate_hijri_date(
            today, maghrib, datetime(2026, 11, 28, 17, 49, tzinfo=tz_wib)
        )
        at_maghrib = calc.calculate_hijri_date(today, maghrib, maghrib)
        after = calc.calculate_hijri_date(
            today, maghrib, datetime(2026, 11, 28, 19, 0, tzinfo=tz_wib)
        )

        self.assertEqual(before["day"], 18)
        self.assertEqual(before["month"], 6)
        self.assertEqual(before["year"], 1448)
        self.assertEqual(before["month_name_en"], "Jumada al-Akhirah")
        self.assertEqual(before["month_name_id"], "Jumadil Akhir")
        self.assertEqual(before["formatted_en"], "18 Jumada al-Akhirah 1448 AH")
        self.assertEqual(before["formatted_id"], "18 Jumadil Akhir 1448 H")
        self.assertEqual(before["offset"], 0)

        self.assertEqual(at_maghrib["day"], 19)
        self.assertEqual(after["day"], 19)
        self.assertEqual(after["formatted_id"], "19 Jumadil Akhir 1448 H")

    def test_hijri_date_with_positive_and_negative_offset(self) -> None:
        tz_wib = timezone(timedelta(hours=7))
        today = date(2026, 11, 28)
        maghrib = datetime(2026, 11, 28, 17, 50, tzinfo=tz_wib)
        before_maghrib = datetime(2026, 11, 28, 12, 0, tzinfo=tz_wib)

        minus_two = calc.calculate_hijri_date(
            today, maghrib, before_maghrib, hijri_offset=-2
        )
        plus_two = calc.calculate_hijri_date(
            today, maghrib, before_maghrib, hijri_offset=2
        )
        after_plus_one = calc.calculate_hijri_date(
            today, maghrib, datetime(2026, 11, 28, 18, 0, tzinfo=tz_wib), hijri_offset=1
        )

        self.assertEqual(minus_two["day"], 16)
        self.assertEqual(minus_two["offset"], -2)
        self.assertEqual(plus_two["day"], 20)
        self.assertEqual(plus_two["offset"], 2)
        self.assertEqual(after_plus_one["day"], 20)
        self.assertEqual(after_plus_one["offset"], 1)


if __name__ == "__main__":
    unittest.main()
