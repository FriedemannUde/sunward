"""Derived daily values: sunshine share and note of a place, map and summary of a day."""

import statistics
from collections.abc import Iterable

from sunward.models import (
    DailyWeather,
    Day,
    DayIndex,
    DayMap,
    DaySummary,
    ForecastDays,
    Note,
    NoteKind,
    RatedPlace,
)
from sunward.places import landmarks

WET_MM = 1.0
GUSTY_KMH = 60.0
SUNNY_SHARE = 0.7
DULL_SUNSHINE_H = 1.0


def sun_share(weather: DailyWeather) -> float:
    """Share of possible sunshine. The model may slightly exceed daylight; cap at 1."""
    if weather.daylight_h <= 0:
        return 0.0
    return min(weather.sunshine_h / weather.daylight_h, 1.0)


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


def map_day(day: Day) -> DayMap:
    daylight = [entry.weather.daylight_h for entry in day.places]
    landmark = landmarks(tuple(entry.place for entry in day.places))
    return DayMap(
        date=day.date,
        run=day.run,
        daylight_h=statistics.median(daylight) if daylight else 0.0,
        places=[
            RatedPlace(
                place=entry.place,
                landmark=landmark.get(entry.place.id),
                weather=entry.weather,
                sun_share=sun_share(entry.weather),
                note=note(entry.weather),
            )
            for entry in day.places
        ],
    )


def summarize(index: DayIndex, days: Iterable[Day]) -> ForecastDays:
    """The sunniest place stands for its day."""
    summaries = []
    for day in days:
        best = max((e.weather for e in day.places), key=lambda w: w.sunshine_h, default=None)
        summaries.append(
            DaySummary(
                date=day.date,
                sunshine_h=best.sunshine_h if best else 0.0,
                sun_share=sun_share(best) if best else 0.0,
            )
        )
    return ForecastDays(run=index.run, ingest=index.ingest, days=summaries)
