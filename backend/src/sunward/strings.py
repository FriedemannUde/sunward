"""German user-facing text, kept in one place for later i18n."""

import datetime as dt

from sunward import config
from sunward.models import ForecastRun, Landmark, Note, NoteKind, Sky, UiText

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

COLUMNS = ("Ort", "Lage", "Sonne", "Anteil", "Max", "Notiz")
LANDMARK = "{distance} km von {place}"
HOUR_COLUMNS = ("Uhr", "Wetter", "Temp.", "Niederschlag", "Wolken")
HOURS_EXPLAINED = "Niederschlag der Stunde davor · Bewölkung in %"
DAY_TITLE = "{weekday}, {date}"
SOURCE = "Quelle: Open-Meteo ({model}), Referenzlauf {reference_model} {run}, abgerufen {fetched}."

WEB = UiText(
    locale="de-DE",
    app_title="Sunward",
    search="Ort oder Gipfel suchen",
    search_empty=(
        "Kein Treffer. Die Karte zeigt die Nordalpen und ihr Vorland: "
        f"Orte ab {config.MIN_POPULATION} Einwohnern und bekannte Gipfel."
    ),
    select_hint=(
        "Die Zahlen auf der Karte zeigen, wie viele Stunden an diesem Tag die Sonne scheinen "
        "soll. Wähle einen Ort oder suche ihn, um sein Wetter zu sehen."
    ),
    feedback="Fehlt etwas oder stimmt etwas nicht? Schreib mir auf Instagram ↗",
    day_title=DAY_TITLE,
    sunshine="Sonne",
    sunshine_of="von {daylight} h",
    tmax="Max. Temperatur",
    precipitation="Niederschlag",
    precipitation_none="keiner",
    gusts="Böen",
    elevation="{elevation} m",
    landmark=LANDMARK,
    route="Google Maps ↗",
    route_start="Start",
    route_start_default="Mein Standort",
    best_of_day="bis {sunshine} h",
    legend="Zahl = Sonnenstunden · {daylight} h möglich",
    cluster_places="{count} Orte",
    cluster_sunshine="Sonne {min}–{max} h",
    cluster_tmax="Max. {min}° bis {max}°",
    cluster_zoom="Klicken zum Hineinzoomen",
    map_controls={
        "AttributionControl.ToggleAttribution": "Quellen der Karte",
        "NavigationControl.ResetBearing": "Karte nach Norden ausrichten",
        "NavigationControl.ZoomIn": "Hineinzoomen",
        "NavigationControl.ZoomOut": "Herauszoomen",
    },
    my_location="Meinen Standort zeigen",
    my_location_denied=(
        "Dein Browser gibt den Standort nicht frei. Erlaube es in den Einstellungen "
        "und tippe noch einmal."
    ),
    my_location_failed="Dein Standort ließ sich nicht bestimmen. Versuch es noch einmal.",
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


def note(n: Note) -> str:
    digits = 1 if n.kind is NoteKind.WET else 0
    value = number(n.value, digits) if n.value is not None else ""
    return NOTES[n.kind].format(value=value)


def landmark(value: Landmark | None) -> str:
    return LANDMARK.format(distance=value.distance_km, place=value.name) if value else ""


def day_title(date: dt.date) -> str:
    return DAY_TITLE.format(weekday=WEEKDAYS[date.weekday()], date=date.strftime("%d.%m.%Y"))


def source(run: ForecastRun, tz: dt.tzinfo) -> str:
    return SOURCE.format(
        model=run.model,
        reference_model=run.reference_model,
        run=run.reference_run.strftime("%d.%m. %H UTC"),
        fetched=run.fetched_at.astimezone(tz).strftime("%d.%m. %H:%M"),
    )
