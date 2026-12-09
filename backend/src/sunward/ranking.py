"""Rating and ranking of places for one day from an origin."""

import statistics

from sunward import daily, travel
from sunward.models import Day, DayMap, DayRanking, Origin, PlaceDay, RatedPlace


def rate(entry: PlaceDay, origin: Origin) -> RatedPlace:
    return RatedPlace(
        place=entry.place,
        weather=entry.weather,
        sun_share=daily.sun_share(entry.weather),
        note=daily.note(entry.weather),
        travel=travel.estimate(origin, entry.place),
    )


def rank_day(day: Day, origin: Origin, max_drive_minutes: int) -> DayRanking:
    """Most sunshine first (to 0.1 h, as stored); shorter drive breaks ties."""
    rated = (rate(entry, origin) for entry in day.places)
    ranked = [r for r in rated if r.travel.minutes <= max_drive_minutes]
    ranked.sort(key=lambda r: (-r.weather.sunshine_h, r.travel.minutes, r.place.name))
    return DayRanking(
        date=day.date,
        run=day.run,
        origin=origin,
        max_drive_minutes=max_drive_minutes,
        places=ranked,
    )


def map_day(day: Day, origin: Origin) -> DayMap:
    daylight = [entry.weather.daylight_h for entry in day.places]
    return DayMap(
        date=day.date,
        run=day.run,
        origin=origin,
        daylight_h=statistics.median(daylight) if daylight else 0.0,
        places=[rate(entry, origin) for entry in day.places],
    )
