"""German user-facing text, kept in one place for later i18n (decision 0004)."""

import datetime as dt

from sunward.models import ForecastRun, Note, NoteKind

WEEKDAYS = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")

NOTES = {
    NoteKind.WET: "Regen / Schnee {value} mm",
    NoteKind.GUSTY: "Böen {value} km/h",
    NoteKind.SUNNY: "sonnig",
    NoteKind.DULL: "trüb",
    NoteKind.MIXED: "wechselhaft",
}

COLUMNS = ("#", "Ort", "Sonne", "Anteil", "Max", "Notiz", "Fahrt")
DAY_TITLE = "{weekday}, {date} – ab {origin}, max. {max_drive} Fahrt"
NO_PLACES = "Keine Orte mit Daten innerhalb der Fahrzeit."
TRAVEL_ESTIMATE = "Fahrzeiten geschätzt (Luftlinie, keine Routenplanung)."
SOURCE = "Quelle: Open-Meteo ({model}), Referenzlauf {reference_model} {run}, abgerufen {fetched}."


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


def source(run: ForecastRun, tz: dt.tzinfo) -> str:
    return SOURCE.format(
        model=run.model,
        reference_model=run.reference_model,
        run=run.reference_run.strftime("%d.%m. %H UTC"),
        fetched=run.fetched_at.astimezone(tz).strftime("%d.%m. %H:%M"),
    )
