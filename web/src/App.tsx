import { useEffect, useMemo, useState } from "react";
import {
  ApiError,
  api,
  type DayIndex,
  type DayMap,
  type DayRanking,
  type Origin,
  type UiText,
} from "./api/client";
import { DayStrip, type DayBest } from "./DayStrip";
import { Legend } from "./Legend";
import { MapView } from "./MapView";
import { Panel } from "./Panel";
import { Formatter, fill } from "./text";

const DEFAULT_ORIGIN = "München";
const RANKING_LIMIT = 10;

function initialDate(index: DayIndex): string {
  const today = new Date().toLocaleDateString("sv-SE"); // ISO date in local time
  return index.dates.find((d) => d >= today) ?? index.dates[0];
}

export function App() {
  const [text, setText] = useState<UiText | null>(null);
  const [index, setIndex] = useState<DayIndex | null>(null);
  const [date, setDate] = useState<string | null>(null);
  const [origin, setOrigin] = useState<Origin | null>(null);
  const [originError, setOriginError] = useState<string | null>(null);
  const [maxDrive, setMaxDrive] = useState(120);
  const [day, setDay] = useState<DayMap | null>(null);
  const [ranking, setRanking] = useState<DayRanking | null>(null);
  const [week, setWeek] = useState<DayBest[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [failure, setFailure] = useState<string | null>(null);

  const format = useMemo(() => (text ? new Formatter(text) : null), [text]);

  useEffect(() => {
    Promise.all([api.text(), api.days(), api.origin(DEFAULT_ORIGIN)])
      .then(([t, i, o]) => {
        setText(t);
        setIndex(i);
        setDate(initialDate(i));
        setOrigin(o);
      })
      .catch((e: unknown) => setFailure(String(e)));
  }, []);

  useEffect(() => {
    if (!date || !origin) return;
    api.dayMap(date, origin.id).then(setDay, (e: unknown) => setFailure(String(e)));
  }, [date, origin]);

  useEffect(() => {
    if (!date || !origin) return;
    api.ranking(date, origin.id, maxDrive, RANKING_LIMIT).then(setRanking, (e: unknown) =>
      setFailure(String(e)),
    );
  }, [date, origin, maxDrive]);

  useEffect(() => {
    if (!index || !origin) return;
    Promise.all(index.dates.map((d) => api.ranking(d, origin.id, maxDrive, 1)))
      .then((rankings) => setWeek(rankings.map((r) => ({ date: r.date, best: r.places[0] }))))
      .catch((e: unknown) => setFailure(String(e)));
  }, [index, origin, maxDrive]);

  async function changeOrigin(query: string): Promise<void> {
    if (!text) return;
    try {
      setOrigin(await api.origin(query));
      setOriginError(null);
      setSelectedId(null);
    } catch (e) {
      if (!(e instanceof ApiError && e.status === 422)) throw e;
      setOriginError(fill(text.unknown_origin, { origin: query }));
    }
  }

  if (failure) return <p className="failure">{failure}</p>;
  if (!format || !day || !date) return <p className="loading">…</p>;

  const selected = day.places.find((p) => p.place.id === selectedId) ?? null;
  return (
    <div className="app">
      <Panel
        format={format}
        day={day}
        ranking={ranking}
        selected={selected}
        originError={originError}
        maxDrive={maxDrive}
        onOrigin={changeOrigin}
        onMaxDrive={setMaxDrive}
        onSelect={setSelectedId}
      />
      <main className="stage">
        <MapView day={day} selectedId={selectedId} onSelect={setSelectedId} format={format} />
        <Legend format={format} day={day} />
        <DayStrip format={format} week={week} selected={date} onSelect={setDate} />
      </main>
    </div>
  );
}
