"""Ranking of places for one day within a drive-time limit."""

import datetime as dt
from collections.abc import Iterable, Mapping

from sunward import daily, travel
from sunward.models import DailyWeather, DayRanking, Origin, Place, RankedPlace


def rank_day(
    date: dt.date,
    origin: Origin,
    places: Iterable[Place],
    weather: Mapping[str, DailyWeather],
    max_drive_minutes: int,
) -> DayRanking:
    """Most sunshine first (to 0.1 h, finer is noise); shorter drive breaks ties.

    Places without data for the date are skipped.
    """
    ranked: list[RankedPlace] = []
    for place in places:
        w = weather.get(place.id)
        if w is None or w.date != date:
            continue
        t = travel.estimate(origin, place)
        if t.minutes > max_drive_minutes:
            continue
        ranked.append(
            RankedPlace(
                place=place, weather=w, sun_share=daily.sun_share(w), note=daily.note(w), travel=t
            )
        )
    ranked.sort(key=lambda r: (-round(r.weather.sunshine_h, 1), r.travel.minutes, r.place.name))
    return DayRanking(date=date, origin=origin, max_drive_minutes=max_drive_minutes, places=ranked)
