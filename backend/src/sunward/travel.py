"""Travel times, estimated from straight-line distance."""

import math
from collections.abc import Iterable

from sunward.models import Origin, Place, TravelTime, TravelTimes

EARTH_RADIUS_KM = 6371.0
DETOUR_FACTOR = 1.35
AVERAGE_SPEED_KMH = 85.0
FIXED_OVERHEAD_MIN = 12.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def estimate(origin: Origin, place: Place) -> TravelTime:
    km = haversine_km(origin.lat, origin.lon, place.lat, place.lon)
    minutes = 0.0 if km < 1 else km * DETOUR_FACTOR / AVERAGE_SPEED_KMH * 60 + FIXED_OVERHEAD_MIN
    return TravelTime(
        origin_id=origin.id, place_id=place.id, minutes=round(minutes), source="estimate"
    )


def estimate_all(origin: Origin, places: Iterable[Place]) -> TravelTimes:
    return TravelTimes(
        origin_id=origin.id,
        source="estimate",
        minutes={place.id: estimate(origin, place).minutes for place in places},
    )
