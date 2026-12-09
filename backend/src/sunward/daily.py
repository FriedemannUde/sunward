"""Derived daily values: sunshine share, sun class and note."""

from bisect import bisect_right

from sunward.models import DailyWeather, Note, NoteKind

WET_MM = 1.0
GUSTY_KMH = 60.0
SUNNY_SHARE = 0.7
DULL_SUNSHINE_H = 1.0
# Lower share bounds of sun classes 1..4; class 0 is below the first.
SUN_CLASS_SHARES = (0.15, 0.4, 0.6, 0.8)


def sun_share(weather: DailyWeather) -> float:
    """Share of possible sunshine. The model may slightly exceed daylight; cap at 1."""
    if weather.daylight_h <= 0:
        return 0.0
    return min(weather.sunshine_h / weather.daylight_h, 1.0)


def sun_class(share: float) -> int:
    """Color step 0..4 of a sunshine share."""
    return bisect_right(SUN_CLASS_SHARES, share)


def note(weather: DailyWeather) -> Note:
    if weather.precipitation_mm >= WET_MM:
        return Note(kind=NoteKind.WET, value=weather.precipitation_mm)
    if weather.gust_max_kmh >= GUSTY_KMH:
        return Note(kind=NoteKind.GUSTY, value=weather.gust_max_kmh)
    if sun_share(weather) >= SUNNY_SHARE:
        return Note(kind=NoteKind.SUNNY)
    if weather.sunshine_h < DULL_SUNSHINE_H:
        return Note(kind=NoteKind.DULL)
    return Note(kind=NoteKind.MIXED)
