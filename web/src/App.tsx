import { useEffect, useMemo, useState } from "react";
import {
  ApiError,
  api,
  type DayIndex,
  type DayMap,
  type DayRanking,
  type Origin,
  type PlaceHours,
  type TravelTimes,
  type UiText,
} from "./api/client";
import { DayStrip } from "./DayStrip";
import { Legend } from "./Legend";
import { MapView } from "./MapView";
import { Panel } from "./Panel";
import { Formatter, fill } from "./text";

function initialDate(index: DayIndex): string {
  const today = new Date().toLocaleDateString("sv-SE"); // ISO date in local time
  return index.dates.find((d) => d >= today) ?? index.dates[0];
}

/** Hand over a response unless the effect that asked for it was cleaned up; returns the cleanup. */
function applyLatest<T>(
  response: Promise<T>,
  apply: (value: T) => void,
  fail: (message: string) => void,
): () => void {
  let current = true;
  response.then(
    (value) => current && apply(value),
    (e: unknown) => current && fail(String(e)),
  );
  return () => {
    current = false;
  };
}

export function App() {
  const [text, setText] = useState<UiText | null>(null);
  const [index, setIndex] = useState<DayIndex | null>(null);
  const [date, setDate] = useState<string | null>(null);
  const [origin, setOrigin] = useState<Origin | null>(null);
  const [originError, setOriginError] = useState<string | null>(null);
  const [maxDrive, setMaxDrive] = useState(120);
  const [day, setDay] = useState<DayMap | null>(null);
  const [travel, setTravel] = useState<TravelTimes | null>(null);
  const [rankings, setRankings] = useState<DayRanking[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [hours, setHours] = useState<PlaceHours | null>(null);
  const [failure, setFailure] = useState<string | null>(null);

  const format = useMemo(() => (text ? new Formatter(text) : null), [text]);

  useEffect(() => {
    Promise.all([api.text(), api.days(), api.origin()])
      .then(([t, i, o]) => {
        setText(t);
        setIndex(i);
        setDate(initialDate(i));
        setOrigin(o);
      })
      .catch((e: unknown) => setFailure(String(e)));
  }, []);

  useEffect(() => {
    if (!date) return;
    return applyLatest(api.dayMap(date), setDay, setFailure);
  }, [date]);

  useEffect(() => {
    if (!origin) return;
    return applyLatest(api.travel(origin.id), setTravel, setFailure);
  }, [origin]);

  useEffect(() => {
    if (!index || !origin) return;
    return applyLatest(api.rankings(index.dates, origin.id, maxDrive), setRankings, setFailure);
  }, [index, origin, maxDrive]);

  useEffect(() => {
    if (!selectedId) return;
    return applyLatest(api.hours(selectedId), setHours, setFailure);
  }, [selectedId]);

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
  if (!format || !day || !date || !origin) return <p className="loading">…</p>;

  const selected = day.places.find((p) => p.place.id === selectedId) ?? null;
  // Until the drive times of a new origin arrive, those of the old one do not apply.
  const minutes = travel?.origin_id === origin.id ? travel.minutes : {};
  return (
    <div className="app">
      <Panel
        format={format}
        day={day}
        origin={origin}
        ranking={rankings.find((r) => r.date === date) ?? null}
        selected={selected}
        selectedMinutes={selected ? minutes[selected.place.id] : undefined}
        selectedHours={hours?.place_id === selectedId ? hours?.days[day.date] : undefined}
        originError={originError}
        maxDrive={maxDrive}
        onOrigin={changeOrigin}
        onMaxDrive={setMaxDrive}
        onSelect={setSelectedId}
      />
      <main className="stage">
        <MapView
          day={day}
          origin={origin}
          selectedId={selectedId}
          onSelect={setSelectedId}
          format={format}
        />
        <Legend format={format} day={day} />
        <DayStrip format={format} rankings={rankings} selected={date} onSelect={setDate} />
      </main>
    </div>
  );
}
