"""Rating and ranking of places for one day from an origin."""

import statistics

from sunward import daily, travel
from sunward.models import Day, DayMap, DayRanking, Origin, PlaceDay, RankedPlace, RatedPlace


def rate(entry: PlaceDay) -> RatedPlace:
    return RatedPlace(
        place=entry.place,
        weather=entry.weather,
        sun_share=daily.sun_share(entry.weather),
        note=daily.note(entry.weather),
    )


def rank_day(day: Day, origin: Origin, max_drive_minutes: int, limit: int) -> DayRanking:
    """Most sunshine first (to 0.1 h, as stored); shorter drive breaks ties."""
    timed = ((entry, travel.estimate(origin, entry.place)) for entry in day.places)
    ranked = [
        RankedPlace(**dict(rate(entry)), travel=time)
        for entry, time in timed
        if time.minutes <= max_drive_minutes
    ]
    ranked.sort(key=lambda r: (-r.weather.sunshine_h, r.travel.minutes, r.place.name))
    return DayRanking(
        date=day.date,
        run=day.run,
        origin=origin,
        max_drive_minutes=max_drive_minutes,
        places=ranked[:limit],
    )


def map_day(day: Day) -> DayMap:
    daylight = [entry.weather.daylight_h for entry in day.places]
    return DayMap(
        date=day.date,
        run=day.run,
        daylight_h=statistics.median(daylight) if daylight else 0.0,
        places=[rate(entry) for entry in day.places],
    )
