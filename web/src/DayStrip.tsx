import type { CSSProperties } from "react";
import type { DaySummary } from "./api/client";
import { fill, type Formatter } from "./text";
import { sunColor } from "./theme";

type Props = {
  format: Formatter;
  days: DaySummary[];
  selected: string;
  onSelect: (date: string) => void;
};

export function DayStrip({ format, days, selected, onSelect }: Props) {
  return (
    <nav className="strip">
      {days.map(({ date, sunshine_h, sun_share }) => (
        <button key={date} className={date === selected ? "active" : ""} onClick={() => onSelect(date)}>
          <span className="strip-text">
            <strong>{format.date(date, { weekday: "short" })} {format.date(date, { day: "numeric" })}</strong>
            <small>
              {fill(format.text.best_of_day, { sunshine: format.number(sunshine_h) })}
            </small>
          </span>
          <span className="strip-bar">
            <span
              style={
                { "--share": `${sun_share * 100}%`, background: sunColor(sun_share) } as CSSProperties
              }
            />
          </span>
        </button>
      ))}
    </nav>
  );
}
