"""HTTP API over the stored forecast; the web app's only data source."""

import datetime as dt

from fastapi import FastAPI, HTTPException
from fastapi.middleware.gzip import GZipMiddleware

from sunward import config, strings
from sunward.daily import map_day, summarize
from sunward.hourly import place_hours
from sunward.models import Day, DayMap, ForecastDays, PlaceHours, UiText
from sunward.store import StoreError, read_day, read_hours, read_index

app = FastAPI(title="Sunward", version="1")
app.add_middleware(GZipMiddleware)


@app.get("/v1/text")
def text() -> UiText:
    return strings.WEB


@app.get("/v1/days")
def days() -> ForecastDays:
    try:
        index = read_index(config.data_dir())
        return summarize(index, (read_day(config.data_dir(), date) for date in index.dates))
    except StoreError as e:
        raise HTTPException(503, str(e)) from None


@app.get("/v1/days/{date}")
def day_map(date: dt.date) -> DayMap:
    return map_day(_day(date))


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
