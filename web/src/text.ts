import type { ForecastRun, RatedPlace, UiText } from "./api/client";

/** Fills `{name}` placeholders of a template from `sunward.strings`. */
export function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (match, key: string) =>
    key in values ? String(values[key]) : match,
  );
}

export class Formatter {
  constructor(readonly text: UiText) {}

  number(value: number, digits = 1): string {
    return new Intl.NumberFormat(this.text.locale, {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    }).format(value);
  }

  /** A calendar date ("2026-12-12") without shifting it into the local time zone. */
  date(iso: string, options: Intl.DateTimeFormatOptions): string {
    return new Intl.DateTimeFormat(this.text.locale, { ...options, timeZone: "UTC" }).format(
      new Date(`${iso}T00:00:00Z`),
    );
  }

  dayTitle(iso: string): string {
    return fill(this.text.day_title, {
      weekday: this.date(iso, { weekday: "long" }),
      date: this.date(iso, { day: "numeric", month: "long" }),
    });
  }

  /** Where a place is: elevation and nearest larger town, as far as known. */
  location({ place, landmark }: RatedPlace): string {
    return [
      place.elevation_m != null && fill(this.text.elevation, { elevation: place.elevation_m }),
      landmark && fill(this.text.landmark, { distance: landmark.distance_km, place: landmark.name }),
    ]
      .filter(Boolean)
      .join(" · ");
  }

  note(rated: RatedPlace): string {
    const { kind, value } = rated.note;
    const formatted = value == null ? "" : new Intl.NumberFormat(this.text.locale).format(value);
    return fill(this.text.notes[kind] ?? kind, { value: formatted });
  }

  source(run: ForecastRun): string {
    const dayMonth = (at: Date, timeZone?: string) =>
      new Intl.DateTimeFormat(this.text.locale, { day: "2-digit", month: "2-digit", timeZone }).format(at);
    const runAt = new Date(run.reference_run);
    const fetchedAt = new Date(run.fetched_at);
    const time = new Intl.DateTimeFormat(this.text.locale, { hour: "2-digit", minute: "2-digit" });
    return fill(this.text.source, {
      model: run.model,
      reference_model: run.reference_model,
      run: `${dayMonth(runAt, "UTC")} ${String(runAt.getUTCHours()).padStart(2, "0")} UTC`,
      fetched: `${dayMonth(fetchedAt)} ${time.format(fetchedAt)}`,
    });
  }
}
