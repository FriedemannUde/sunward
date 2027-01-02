import { useEffect, useRef } from "react";
import type { DayMap, Hour, RatedPlace } from "./api/client";
import { HourStrip } from "./HourStrip";
import { RouteLink } from "./RouteLink";
import { fill, type Formatter } from "./text";

const INSTAGRAM = "https://www.instagram.com/friedemannude/";

type Props = {
  format: Formatter;
  day: DayMap;
  selected: RatedPlace | null;
  selectedHours: Hour[] | undefined;
  onClose: () => void;
};

export function Panel({ format, day, selected, selectedHours, onClose }: Props) {
  const { text } = format;
  return (
    <aside className="panel">
      <header>
        <div className="brand">
          <span className="sun-dot" />
          {text.app_title}
        </div>
        <h1>{format.dayTitle(day.date)}</h1>
      </header>

      {selected ? (
        <PlaceCard format={format} rated={selected} hours={selectedHours} onClose={onClose} />
      ) : (
        <p className="muted">{text.select_hint}</p>
      )}

      <footer className="muted">
        <a className="feedback" href={INSTAGRAM} target="_blank" rel="noreferrer">
          {text.feedback}
        </a>
        {format.source(day.run)} {text.attribution}
      </footer>
    </aside>
  );
}

type PlaceCardProps = {
  format: Formatter;
  rated: RatedPlace;
  hours: Hour[] | undefined;
  onClose: () => void;
};

function PlaceCard({ format, rated, hours, onClose }: PlaceCardProps) {
  const { text } = format;
  const { place, weather } = rated;
  const card = useRef<HTMLElement>(null);
  useEffect(() => {
    card.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [place.id]);
  return (
    <section className="card" ref={card}>
      <button className="close" onClick={onClose} aria-label="×">
        ×
      </button>
      <h2>{place.name}</h2>
      <p className="muted">{format.location(rated)}</p>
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
      <RouteLink format={format} place={place} />
      <HourStrip key={weather.date} format={format} date={weather.date} hours={hours} />
    </section>
  );
}
