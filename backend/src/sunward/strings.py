"""German user-facing text, kept in one place for later i18n."""

import datetime as dt

from sunward import config
from sunward.models import ForecastRun, Note, NoteKind, Sky, UiText

WEEKDAYS = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")

NOTES = {
    NoteKind.WET: "Regen / Schnee {value} mm",
    NoteKind.GUSTY: "Böen {value} km/h",
    NoteKind.SUNNY: "sonnig",
    NoteKind.DULL: "trüb",
    NoteKind.MIXED: "wechselhaft",
}

SKY = {
    Sky.CLEAR: "klar",
    Sky.PARTLY_CLOUDY: "wolkig",
    Sky.CLOUDY: "bedeckt",
    Sky.FOG: "Nebel",
    Sky.RAIN: "Regen",
    Sky.SNOW: "Schnee",
    Sky.THUNDERSTORM: "Gewitter",
}

COLUMNS = ("#", "Ort", "Sonne", "Anteil", "Max", "Notiz", "Fahrt")
HOUR_COLUMNS = ("Uhr", "Wetter", "Temp.", "Niederschlag", "Wolken")
HOURS_EXPLAINED = "Niederschlag der Stunde davor · Bewölkung in %"
HOURS_TITLE = "{place}, {weekday}, {date}"
DAY_TITLE = "{weekday}, {date} – ab {origin}, max. {max_drive} Fahrt"
NO_PLACES = "Keine Orte mit Daten innerhalb der Fahrzeit."
TRAVEL_ESTIMATE = "Fahrzeiten geschätzt (Luftlinie, keine Routenplanung)."
SOURCE = "Quelle: Open-Meteo ({model}), Referenzlauf {reference_model} {run}, abgerufen {fetched}."

WEB = UiText(
    locale="de-DE",
    app_title="Sunward",
    origin="Ab {origin}",
    origin_placeholder="Startort",
    unknown_origin="Unbekannter Ort: {origin}",
    max_drive="max. Fahrzeit",
    max_drive_hours=list(config.MAX_DRIVE_HOURS),
    hours="{hours} h",
    day_title="{weekday}, {date}",
    sunshine="Sonne",
    sunshine_of="von {daylight} h",
    tmax="Max. Temperatur",
    precipitation="Niederschlag",
    precipitation_none="keiner",
    gusts="Böen",
    elevation="{elevation} m",
    drive="Fahrt ≈ {duration}",
    ranking_title="Sonnigste Orte",
    ranking_columns="Fahrt · Sonne · Max",
    no_places=NO_PLACES,
    best_within_reach="bis {sunshine} h",
    legend="Sonnenstunden · {daylight} h möglich",
    cluster_places="{count} Orte",
    cluster_sunshine="Sonne {min}–{max} h",
    cluster_tmax="Max. {min}° bis {max}°",
    cluster_zoom="Klicken zum Hineinzoomen",
    travel_estimate=TRAVEL_ESTIMATE,
    source=SOURCE,
    attribution="Wetter: Open-Meteo (CC BY 4.0) · Orte: GeoNames (CC BY 4.0)",
    notes=NOTES,
    hours_title="Stündlich",
    hours_explained=HOURS_EXPLAINED,
    hour="{hour} Uhr",
    sky=SKY,
)


def number(value: float, digits: int = 1) -> str:
    rounded = round(value, digits) + 0.0  # + 0.0 turns -0.0 into 0.0
    return f"{rounded:.{digits}f}".replace(".", ",")


def duration(minutes: int) -> str:
    return f"{minutes // 60}:{minutes % 60:02d} h"


def note(n: Note) -> str:
    digits = 1 if n.kind is NoteKind.WET else 0
    value = number(n.value, digits) if n.value is not None else ""
    return NOTES[n.kind].format(value=value)


def day_title(date: dt.date, origin: str, max_drive_minutes: int) -> str:
    return DAY_TITLE.format(
        weekday=WEEKDAYS[date.weekday()],
        date=date.strftime("%d.%m.%Y"),
        origin=origin,
        max_drive=duration(max_drive_minutes),
    )


def hours_title(place: str, date: dt.date) -> str:
    return HOURS_TITLE.format(
        place=place, weekday=WEEKDAYS[date.weekday()], date=date.strftime("%d.%m.%Y")
    )


def source(run: ForecastRun, tz: dt.tzinfo) -> str:
    return SOURCE.format(
        model=run.model,
        reference_model=run.reference_model,
        run=run.reference_run.strftime("%d.%m. %H UTC"),
        fetched=run.fetched_at.astimezone(tz).strftime("%d.%m. %H:%M"),
    )
