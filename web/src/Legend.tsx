import type { DayMap } from "./api/client";
import { fill, type Formatter } from "./text";
import { SUN_COLORS } from "./theme";

/** Sun classes with their lower bounds in hours of the day's possible sunshine. */
export function Legend({ format, day }: { format: Formatter; day: DayMap }) {
  const bounds = [0, ...day.sun_class_shares.map((share) => share * day.daylight_h)];
  return (
    <div className="legend">
      <h3>{fill(format.text.legend, { daylight: format.number(day.daylight_h) })}</h3>
      <div className="legend-steps">
        {SUN_COLORS.map((color, i) => (
          <div key={color}>
            <span style={{ background: color }} />
            <small>{format.number(bounds[i])}</small>
          </div>
        ))}
      </div>
    </div>
  );
}
