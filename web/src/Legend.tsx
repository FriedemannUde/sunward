import type { DayMap } from "./api/client";
import { fill, type Formatter } from "./text";
import { SUN_RAMP } from "./theme";

const TICKS = [0, 0.25, 0.5, 0.75, 1];
const GRADIENT = `linear-gradient(to right, ${SUN_RAMP.map(([at, c]) => `${c} ${at * 100}%`).join(", ")})`;

/** The sunshine ramp with hours of the day's possible sunshine. */
export function Legend({ format, day }: { format: Formatter; day: DayMap }) {
  return (
    <div className="legend">
      <h3>{fill(format.text.legend, { daylight: format.number(day.daylight_h) })}</h3>
      <div className="legend-ramp" style={{ background: GRADIENT }} />
      <div className="legend-ticks">
        {TICKS.map((share) => (
          <small key={share}>{format.number(share * day.daylight_h)}</small>
        ))}
      </div>
    </div>
  );
}
