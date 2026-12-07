"""Ranking of places for one day within a drive-time limit."""

from sunward import daily, travel
from sunward.models import Day, DayRanking, Origin, RankedPlace


def rank_day(day: Day, origin: Origin, max_drive_minutes: int) -> DayRanking:
    """Most sunshine first (to 0.1 h, finer is noise); shorter drive breaks ties."""
    ranked: list[RankedPlace] = []
    for entry in day.places:
        t = travel.estimate(origin, entry.place)
        if t.minutes > max_drive_minutes:
            continue
        w = entry.weather
        ranked.append(
            RankedPlace(
                place=entry.place,
                weather=w,
                sun_share=daily.sun_share(w),
                note=daily.note(w),
                travel=t,
            )
        )
    ranked.sort(key=lambda r: (-round(r.weather.sunshine_h, 1), r.travel.minutes, r.place.name))
    return DayRanking(
        date=day.date,
        run=day.run,
        origin=origin,
        max_drive_minutes=max_drive_minutes,
        places=ranked,
    )
