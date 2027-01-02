import { useEffect, useMemo, useState } from "react";
import {
  api,
  type DayMap,
  type DaySummary,
  type Place,
  type PlaceHours,
  type RatedPlace,
  type UiText,
} from "./api/client";
import { DayStrip } from "./DayStrip";
import { Legend } from "./Legend";
import { MapView } from "./MapView";
import { Panel } from "./Panel";
import { PlaceSearch } from "./PlaceSearch";
import { Formatter } from "./text";

function initialDate(days: DaySummary[]): string {
  const today = new Date().toLocaleDateString("sv-SE"); // ISO date in local time
  return (days.find(({ date }) => date >= today) ?? days[0]).date;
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
  const [days, setDays] = useState<DaySummary[]>([]);
  const [date, setDate] = useState<string | null>(null);
  const [day, setDay] = useState<DayMap | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [target, setTarget] = useState<Place | null>(null);
  const [hours, setHours] = useState<PlaceHours | null>(null);
  const [failure, setFailure] = useState<string | null>(null);

  const format = useMemo(() => (text ? new Formatter(text) : null), [text]);

  useEffect(() => {
    Promise.all([api.text(), api.days()])
      .then(([text, { days }]) => {
        setText(text);
        setDays(days);
        setDate(initialDate(days));
      })
      .catch((e: unknown) => setFailure(String(e)));
  }, []);

  useEffect(() => {
    if (!date) return;
    return applyLatest(api.dayMap(date), setDay, setFailure);
  }, [date]);

  useEffect(() => {
    if (!selectedId) return;
    return applyLatest(api.hours(selectedId), setHours, setFailure);
  }, [selectedId]);

  function goTo({ place }: RatedPlace): void {
    setSelectedId(place.id);
    setTarget({ ...place }); // a new object, so the same place can be found again
  }

  if (failure) return <p className="failure">{failure}</p>;
  if (!format || !day || !date) return <p className="loading">…</p>;

  return (
    <div className="app">
      <PlaceSearch format={format} places={day.places} onPick={goTo} />
      <Panel
        format={format}
        day={day}
        selected={day.places.find((p) => p.place.id === selectedId) ?? null}
        selectedHours={hours?.place_id === selectedId ? hours?.days[day.date] : undefined}
        onClose={() => setSelectedId(null)}
      />
      <main className="stage">
        <MapView
          day={day}
          selectedId={selectedId}
          target={target}
          onSelect={setSelectedId}
          format={format}
        />
        <Legend format={format} day={day} />
        <DayStrip format={format} days={days} selected={date} onSelect={setDate} />
      </main>
    </div>
  );
}
