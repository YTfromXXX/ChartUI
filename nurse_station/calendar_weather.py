"""Calendars as a fictional 'weather report' instrument for the travel log. Pure integer arithmetic, offline.

Gregorian, Julian and Coptic (the Era of Diocletian, years AM) are exact arithmetic calendars. The Islamic calendar here is the TABULAR (civil) approximation: the observed calendar
depends on the moon sighting and can differ by a day or two. This is a teaching toy and a story device: it is NOT a weather forecast and NOT a religious calendar authority."""

COPTIC_MONTHS = ["Thout", "Paopi", "Hathor", "Koiak", "Tobi", "Meshir", "Paremhat", "Paremoude", "Pashons", "Paoni", "Epip", "Mesori", "Pi Kogi Enavot"]
ISLAMIC_MONTHS = ["Muharram", "Safar", "Rabi' I", "Rabi' II", "Jumada I", "Jumada II", "Rajab", "Sha'ban", "Ramadan", "Shawwal", "Dhu al-Qa'dah", "Dhu al-Hijjah"]


def gregorian_to_jdn(y, m, d):
    a = (14 - m) // 12
    y2, m2 = y + 4800 - a, m + 12 * a - 3
    return d + (153 * m2 + 2) // 5 + 365 * y2 + y2 // 4 - y2 // 100 + y2 // 400 - 32045


def julian_to_jdn(y, m, d):
    a = (14 - m) // 12
    y2, m2 = y + 4800 - a, m + 12 * a - 3
    return d + (153 * m2 + 2) // 5 + 365 * y2 + y2 // 4 - 32083


def jdn_to_gregorian(j):
    a = j + 32044
    b = (4 * a + 3) // 146097
    c = a - 146097 * b // 4
    d = (4 * c + 3) // 1461
    e = c - 1461 * d // 4
    m = (5 * e + 2) // 153
    return 100 * b + d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1


def jdn_to_julian(j):
    c = j + 32082
    d = (4 * c + 3) // 1461
    e = c - 1461 * d // 4
    m = (5 * e + 2) // 153
    return d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1


COPTIC_EPOCH = julian_to_jdn(284, 8, 29)        # 1 Thout of year 1 (the Era of Diocletian)
ISLAMIC_EPOCH = julian_to_jdn(622, 7, 16)       # 1 Muharram of year 1 (civil/tabular reckoning)


def coptic_to_jdn(y, m, d):
    return COPTIC_EPOCH + 365 * (y - 1) + y // 4 + 30 * (m - 1) + d - 1


def jdn_to_coptic(j):
    y = (4 * (j - COPTIC_EPOCH) + 1463) // 1461
    m = (j - coptic_to_jdn(y, 1, 1)) // 30 + 1
    return y, m, j - coptic_to_jdn(y, m, 1) + 1


def islamic_to_jdn(y, m, d):
    return d + -((-59 * (m - 1)) // 2) + (y - 1) * 354 + (3 + 11 * y) // 30 + ISLAMIC_EPOCH - 1      # ceil(29.5 * (m - 1)) in integers


def jdn_to_islamic(j):
    y = (30 * (j - ISLAMIC_EPOCH) + 10646) // 10631
    m = min(12, -((-2 * (j - (29 + islamic_to_jdn(y, 1, 1)))) // 59) + 1)
    return y, m, j - islamic_to_jdn(y, m, 1) + 1


def calendar_report(y, m, d):
    """One Gregorian date shown in the other calendars, plus a short 'weather' line. Teaching toy; see the module docstring."""
    if not (isinstance(y, int) and isinstance(m, int) and isinstance(d, int)) or not (1583 <= y <= 2400) or jdn_to_gregorian(gregorian_to_jdn(y, m, d)) != (y, m, d):
        raise ValueError("a valid Gregorian date from 1583 to 2400 is required")
    j = gregorian_to_jdn(y, m, d)
    jy, jm, jd = jdn_to_julian(j)
    cy, cm, cd = jdn_to_coptic(j)
    iy, im, idd = jdn_to_islamic(j)
    return {"gregorian": (y, m, d), "julian": (jy, jm, jd), "coptic": (cy, COPTIC_MONTHS[cm - 1], cd), "islamic_tabular": (iy, ISLAMIC_MONTHS[im - 1], idd),
            "julian_lag_days": julian_to_jdn(y, m, d) - j}          # the Julian calendar shows this many days earlier than the Gregorian one (13 from 1900-03-01 to 2100-02-28)


def weather_line(report):
    """A one-line story 'forecast' built only from the calendar numbers. Always labelled as a demo."""
    lag = report["julian_lag_days"]
    cy, cmon, cd = report["coptic"]
    iy, imon, idd = report["islamic_tabular"]
    return "暦の天気(デモ・天気予報ではありません): ユリウス暦は%d日おくれ、殉教者紀元%d年(%s月%d日)、イスラム暦(表計算)%d年(%s月%d日)。" % (lag, cy, cmon, cd, iy, imon, idd)
