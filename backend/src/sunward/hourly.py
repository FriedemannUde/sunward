"""Derived hourly values: the sky of an hour."""

from collections.abc import Iterable, Iterator

from sunward.models import HOURS_PER_DAY, ForecastRun, Hour, HourlyWeather, PlaceHours, Sky

CLEAR_BELOW_PCT = 20
CLOUDY_FROM_PCT = 80
SNOW_UP_TO_C = 1
# WMO weather codes
FOG = {45, 48}
RAIN = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82}
SNOW = {71, 73, 75, 77, 85, 86}
THUNDERSTORM = {95, 96, 97, 99}


def sky(
    *, temperature_c: float, cloud_cover_pct: float, precipitation_mm: float, weather_code: int
) -> Sky:
    """What an hour looks like, consistent with the amounts shown next to it.

    `best_match` blends models per variable, so the code can report a dry sky in a wet
    hour and the reverse. The amounts decide; the code adds what they cannot tell. Where
    it names no kind of precipitation, the temperature does.
    """
    if weather_code in THUNDERSTORM:
        return Sky.THUNDERSTORM
    if precipitation_mm > 0:
        cold = weather_code not in RAIN and temperature_c <= SNOW_UP_TO_C
        return Sky.SNOW if weather_code in SNOW or cold else Sky.RAIN
    if weather_code in FOG:
        return Sky.FOG
    if cloud_cover_pct < CLEAR_BELOW_PCT:
        return Sky.CLEAR
    return Sky.PARTLY_CLOUDY if cloud_cover_pct < CLOUDY_FROM_PCT else Sky.CLOUDY


def place_hours(place_id: str, run: ForecastRun, days: Iterable[HourlyWeather]) -> PlaceHours:
    return PlaceHours(place_id=place_id, run=run, days={d.date: list(_hours(d)) for d in days})


def _hours(day: HourlyWeather) -> Iterator[Hour]:
    for h in range(HOURS_PER_DAY):
        temperature, clouds = day.temperature_c[h], day.cloud_cover_pct[h]
        precipitation = day.precipitation_mm[h]
        yield Hour(
            temperature_c=temperature,
            cloud_cover_pct=clouds,
            precipitation_mm=precipitation,
            sky=sky(
                temperature_c=temperature,
                cloud_cover_pct=clouds,
                precipitation_mm=precipitation,
                weather_code=day.weather_code[h],
            ),
            is_day=day.is_day[h],
        )
