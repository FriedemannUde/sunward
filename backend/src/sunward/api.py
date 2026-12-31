"""HTTP API over the stored forecast; the web app's only data source."""

import datetime as dt
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.gzip import GZipMiddleware

from sunward import config, strings, travel
from sunward.hourly import place_hours
from sunward.models import (
    Day,
    DayIndex,
    DayMap,
    DayRanking,
    Origin,
    Place,
    PlaceHours,
    TravelTimes,
    UiText,
)
from sunward.places import resolve_origin
from sunward.ranking import map_day, rank_day
from sunward.store import StoreError, read_day, read_hours, read_index, read_places

app = FastAPI(title="Sunward", version="1")
app.add_middleware(GZipMiddleware)

OriginQuery = Annotated[str, Query(description="Place name, place id or lat,lon")]


@app.get("/v1/text")
def text() -> UiText:
    return strings.WEB


@app.get("/v1/origin")
def origin(query: OriginQuery = config.DEFAULT_ORIGIN) -> Origin:
    """Resolve a start location once; its id works as `origin` in the other endpoints."""
    return _origin(query)


@app.get("/v1/travel")
def travel_times(origin: OriginQuery = config.DEFAULT_ORIGIN) -> TravelTimes:
    """Drive times from the origin to every place, by place id."""
    return travel.estimate_all(_origin(origin), _places())


@app.get("/v1/days")
def days() -> DayIndex:
    try:
        return read_index(config.data_dir())
    except StoreError as e:
        raise HTTPException(503, str(e)) from None


@app.get("/v1/days/{date}")
def day_map(date: dt.date) -> DayMap:
    return map_day(_day(date))


@app.get("/v1/days/{date}/ranking")
def day_ranking(
    date: dt.date,
    origin: OriginQuery = config.DEFAULT_ORIGIN,
    max_drive_minutes: Annotated[int, Query(ge=0, le=24 * 60)] = 120,
    limit: Annotated[int, Query(ge=1, le=100)] = config.RANKING_LIMIT,
) -> DayRanking:
    return rank_day(_day(date), _origin(origin), max_drive_minutes, limit)


@app.get("/v1/places/{place_id}/hours")
def hours(place_id: str) -> PlaceHours:
    try:
        index = read_index(config.data_dir())
        stored = read_hours(config.data_dir(), index.dates)
    except StoreError as e:
        raise HTTPException(503, str(e)) from None
    if place_id not in stored:
        raise HTTPException(404, f"no forecast for {place_id}")
    return place_hours(place_id, index.run, stored[place_id])


def _day(date: dt.date) -> Day:
    try:
        if date not in read_index(config.data_dir()).dates:
            raise HTTPException(404, f"{date} is outside the stored forecast")
        return read_day(config.data_dir(), date)
    except StoreError as e:
        raise HTTPException(503, str(e)) from None


def _origin(query: str) -> Origin:
    try:
        return resolve_origin(_places(), query)
    except LookupError as e:
        raise HTTPException(422, str(e)) from None


def _places() -> tuple[Place, ...]:
    try:
        return read_places(config.data_dir())
    except StoreError as e:
        raise HTTPException(503, str(e)) from None
