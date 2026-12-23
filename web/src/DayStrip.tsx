import type { CSSProperties } from "react";
import type { DayRanking } from "./api/client";
import { fill, type Formatter } from "./text";
import { sunColor } from "./theme";

type Props = {
  format: Formatter;
  rankings: DayRanking[];
  selected: string;
  onSelect: (date: string) => void;
};

export function DayStrip({ format, rankings, selected, onSelect }: Props) {
  return (
    <nav className="strip">
      {rankings.map(({ date, places: [best] }) => (
        <button key={date} className={date === selected ? "active" : ""} onClick={() => onSelect(date)}>
          <span className="strip-text">
            <strong>{format.date(date, { weekday: "short" })} {format.date(date, { day: "numeric" })}</strong>
            <small>
              {best ? fill(format.text.best_within_reach, { sunshine: format.number(best.weather.sunshine_h) }) : "–"}
            </small>
          </span>
          <span className="strip-bar">
            <span
              style={
                {
                  "--share": `${(best?.sun_share ?? 0) * 100}%`,
                  background: sunColor(best?.sun_share ?? 0),
                } as CSSProperties
              }
            />
          </span>
        </button>
      ))}
    </nav>
  );
}
