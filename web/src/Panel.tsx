import { useState } from "react";
import type { DayMap, DayRanking, RatedPlace } from "./api/client";
import { fill, type Formatter } from "./text";
import { sunColor } from "./theme";

const DRIVE_HOURS = [1, 2, 3, 4];

type Props = {
  format: Formatter;
  day: DayMap;
  ranking: DayRanking | null;
  selected: RatedPlace | null;
  originError: string | null;
  maxDrive: number;
  onOrigin: (query: string) => void;
  onMaxDrive: (minutes: number) => void;
  onSelect: (id: string | null) => void;
};

export function Panel(props: Props) {
  const { format, day, ranking, selected } = props;
  const { text } = format;
  return (
    <aside className="panel">
      <header>
        <div className="brand">
          <span className="sun-dot" />
          {text.app_title}
        </div>
        <h1>{format.dayTitle(day.date)}</h1>
        <p className="muted">{fill(text.origin, { origin: day.origin.name })}</p>
        <OriginForm {...props} />
      </header>

      {selected && <PlaceCard format={format} rated={selected} onClose={() => props.onSelect(null)} />}

      <section className="ranking">
        <div className="ranking-head">
          <h2>{text.ranking_title}</h2>
          <span>{text.ranking_columns}</span>
        </div>
        {ranking && ranking.places.length === 0 && <p className="muted">{text.no_places}</p>}
        <ol>
          {ranking?.places.map((r, i) => (
            <li key={r.place.id}>
              <button onClick={() => props.onSelect(r.place.id)}>
                <span className="rank">{i + 1}</span>
                <span className="name">
                  {r.place.name}
                  <span className="bar" style={{ width: `${r.sun_share * 100}%`, background: sunColor(r.sun_share) }} />
                </span>
                <span className="muted">≈ {format.duration(r.travel.minutes)}</span>
                <span className="sun">{format.number(r.weather.sunshine_h)} h</span>
                <span>{r.weather.tmax_c}°</span>
              </button>
            </li>
          ))}
        </ol>
      </section>

      <footer className="muted">
        {text.travel_estimate} {format.source(day.run)} {text.attribution}
      </footer>
    </aside>
  );
}

function OriginForm({ format, originError, maxDrive, onOrigin, onMaxDrive }: Props) {
  const { text } = format;
  const [query, setQuery] = useState("");
  return (
    <form
      className="origin"
      onSubmit={(e) => {
        e.preventDefault();
        if (query.trim()) onOrigin(query.trim());
      }}
    >
      <input
        value={query}
        placeholder={text.origin_placeholder}
        aria-label={text.origin_placeholder}
        onChange={(e) => setQuery(e.target.value)}
      />
      {originError && <p className="error">{originError}</p>}
      <div className="segmented" role="group" aria-label={text.max_drive}>
        <span>{text.max_drive}</span>
        {DRIVE_HOURS.map((h) => (
          <button
            type="button"
            key={h}
            className={maxDrive === h * 60 ? "active" : ""}
            onClick={() => onMaxDrive(h * 60)}
          >
            {fill(text.hours, { hours: h })}
          </button>
        ))}
      </div>
    </form>
  );
}

function PlaceCard({ format, rated, onClose }: { format: Formatter; rated: RatedPlace; onClose: () => void }) {
  const { text } = format;
  const { place, weather, travel } = rated;
  const meta = [
    place.elevation_m != null && fill(text.elevation, { elevation: place.elevation_m }),
    fill(text.drive, { duration: format.duration(travel.minutes) }),
  ].filter(Boolean);
  return (
    <section className="card">
      <button className="close" onClick={onClose} aria-label="×">
        ×
      </button>
      <h2>{place.name}</h2>
      <p className="muted">{meta.join(" · ")}</p>
      <dl>
        <div>
          <dt>{text.sunshine}</dt>
          <dd>
            <strong className="sun">{format.number(weather.sunshine_h)} h</strong>{" "}
            <small>{fill(text.sunshine_of, { daylight: format.number(weather.daylight_h) })}</small>
          </dd>
        </div>
        <div>
          <dt>{text.tmax}</dt>
          <dd>
            <strong>{weather.tmax_c}°</strong>
          </dd>
        </div>
        <div>
          <dt>{text.precipitation}</dt>
          <dd>
            <strong>
              {weather.precipitation_mm > 0
                ? `${format.number(weather.precipitation_mm)} mm`
                : text.precipitation_none}
            </strong>
          </dd>
        </div>
        <div>
          <dt>{text.gusts}</dt>
          <dd>
            <strong>{weather.gust_max_kmh} km/h</strong>
          </dd>
        </div>
      </dl>
      <p className="note">{format.note(rated)}</p>
    </section>
  );
}
