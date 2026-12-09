import type { RatedPlace } from "./api/client";
import { fill, type Formatter } from "./text";
import { sunColor } from "./theme";

export type DayBest = { date: string; best: RatedPlace | undefined };

type Props = {
  format: Formatter;
  week: DayBest[];
  selected: string;
  onSelect: (date: string) => void;
};

export function DayStrip({ format, week, selected, onSelect }: Props) {
  return (
    <nav className="strip">
      {week.map(({ date, best }) => (
        <button key={date} className={date === selected ? "active" : ""} onClick={() => onSelect(date)}>
          <span className="strip-text">
            <strong>{format.date(date, { weekday: "short", day: "numeric" })}</strong>
            <small>
              {best ? fill(format.text.best_within_reach, { sunshine: format.number(best.weather.sunshine_h) }) : "–"}
            </small>
          </span>
          <span className="strip-bar">
            <span
              style={{
                height: `${(best?.sun_share ?? 0) * 100}%`,
                background: sunColor(best?.sun_share ?? 0),
              }}
            />
          </span>
        </button>
      ))}
    </nav>
  );
}
