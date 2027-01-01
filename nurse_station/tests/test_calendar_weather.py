import importlib.util
import pathlib
import pytest

NS = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("calendar_weather", NS / "calendar_weather.py")
cw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cw)


def test_gregorian_and_julian_anchors_and_the_reform_of_1582():
    assert cw.gregorian_to_jdn(2000, 1, 1) == 2451545
    assert cw.jdn_to_julian(cw.gregorian_to_jdn(1582, 10, 15)) == (1582, 10, 5)                # the day after Julian 4 October 1582
    assert cw.jdn_to_gregorian(cw.gregorian_to_jdn(2000, 2, 29)) == (2000, 2, 29) and cw.jdn_to_gregorian(cw.gregorian_to_jdn(1900, 3, 1)) == (1900, 3, 1)
    assert cw.jdn_to_gregorian(cw.gregorian_to_jdn(1900, 2, 28) + 1) == (1900, 3, 1)           # 1900 is not a Gregorian leap year
    assert cw.jdn_to_julian(cw.julian_to_jdn(1900, 2, 28) + 1) == (1900, 2, 29)                # but it is a Julian one


@pytest.mark.parametrize("year,lag", [(1600, 10), (1750, 11), (1850, 12), (2000, 13), (2027, 13), (2150, 14)])
def test_julian_lag_in_each_century_matches_the_known_values(year, lag):
    assert cw.calendar_report(year, 1, 1)["julian_lag_days"] == lag


def test_coptic_calendar_is_the_era_of_diocletian_with_known_new_years_and_a_four_year_cycle():
    assert cw.COPTIC_EPOCH == cw.julian_to_jdn(284, 8, 29)                                       # 1 Thout, year 1 (the owner's Diocletian era)
    assert cw.jdn_to_gregorian(cw.coptic_to_jdn(1743, 1, 1)) == (2026, 9, 11) and cw.jdn_to_gregorian(cw.coptic_to_jdn(1742, 1, 1)) == (2025, 9, 11)
    assert cw.jdn_to_gregorian(cw.coptic_to_jdn(1744, 1, 1)) == (2027, 9, 12)                   # the new year moves to 12 September before a Gregorian leap year
    assert cw.coptic_to_jdn(5, 1, 1) - cw.coptic_to_jdn(1, 1, 1) == 1461
    assert cw.calendar_report(2027, 1, 1)["coptic"] == (1743, "Koiak", 23)


def test_islamic_tabular_calendar_has_the_thirty_year_cycle_and_its_epoch():
    assert cw.ISLAMIC_EPOCH == cw.julian_to_jdn(622, 7, 16)
    assert cw.islamic_to_jdn(31, 1, 1) - cw.islamic_to_jdn(1, 1, 1) == 10631
    assert cw.jdn_to_islamic(cw.ISLAMIC_EPOCH) == (1, 1, 1)
    assert cw.calendar_report(2027, 1, 1)["islamic_tabular"] == (1448, "Rajab", 22)           # tabular: the observed date may differ by a day or two


def test_every_day_from_1600_to_2199_round_trips_in_all_four_calendars():
    bad = []
    for j in range(cw.gregorian_to_jdn(1600, 1, 1), cw.gregorian_to_jdn(2200, 1, 1)):
        if (cw.gregorian_to_jdn(*cw.jdn_to_gregorian(j)), cw.julian_to_jdn(*cw.jdn_to_julian(j)), cw.coptic_to_jdn(*cw.jdn_to_coptic(j)), cw.islamic_to_jdn(*cw.jdn_to_islamic(j))) != (j, j, j, j):
            bad.append(j)
    assert bad == []


def test_the_report_rejects_bad_dates_and_the_weather_line_is_labelled_a_demo():
    for bad in ((2027, 2, 30), (1500, 1, 1), (2027, 13, 1), (2027, 1, 0), (2500, 1, 1), (2027.5, 1, 1), ("2027", 1, 1)):
        with pytest.raises(ValueError):
            cw.calendar_report(*bad)
    line = cw.weather_line(cw.calendar_report(2027, 1, 1))
    assert "デモ" in line and "天気予報ではありません" in line and "13日おくれ" in line and "殉教者紀元1743年" in line and "表計算" in line
    assert "TABULAR" in cw.__doc__ and "NOT a weather forecast" in cw.__doc__
