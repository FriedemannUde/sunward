import { useState } from "react";
import type { Place } from "./api/client";
import { NO_SUGGESTIONS } from "./suggestions";
import type { Formatter } from "./text";

const START = "sunward.start";

/** Google Maps directions; without a start they begin at the user's location. */
function routeUrl({ lat, lon }: Place, start: string): string {
  const query = new URLSearchParams({
    api: "1",
    destination: `${lat},${lon}`, // names are ambiguous
    travelmode: "driving",
  });
  if (start.trim()) query.set("origin", start.trim());
  return `https://www.google.com/maps/dir/?${query}`;
}

/** The start is any text Google Maps understands, kept in this browser. */
export function RouteLink({ format: { text }, place }: { format: Formatter; place: Place }) {
  const [start, setStart] = useState(() => localStorage.getItem(START) ?? "");
  return (
    <div className="route">
      <label>
        <span className="muted">{text.route_start}</span>
        <input
          {...NO_SUGGESTIONS}
          name="start"
          value={start}
          placeholder={text.route_start_default}
          onChange={(e) => {
            setStart(e.target.value);
            localStorage.setItem(START, e.target.value);
          }}
        />
      </label>
      <a href={routeUrl(place, start)} target="_blank" rel="noreferrer">
        {text.route}
      </a>
    </div>
  );
}
