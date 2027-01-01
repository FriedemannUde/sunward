import type { ReactNode } from "react";
import type { Hour } from "./api/client";

const CLOUD = "M9 25a6 6 0 0 1 .6-12 8 8 0 0 1 15.2 1.6A5.3 5.3 0 0 1 24.5 25z";
const RAYS = [0, 45, 90, 135, 180, 225, 270, 315];

const sun = (
  <g className="sky-sun">
    <circle cx="16" cy="16" r="6" />
    {RAYS.map((angle) => (
      <path key={angle} d="M16 4v3" transform={`rotate(${angle} 16 16)`} />
    ))}
  </g>
);
const moon = <path className="sky-moon" d="M21 19.5A9 9 0 0 1 13 6a10 10 0 1 0 12.5 12.5 9 9 0 0 1-4.5 1z" />;
const cloud = <path className="sky-cloud" d={CLOUD} />;
/** The cloud moved up to make room for what falls from it. */
const high = <g transform="translate(0 -5)">{cloud}</g>;

/** The sun or moon small in the corner, behind a cloud. */
function behind(light: ReactNode): ReactNode {
  return <g transform="translate(11 -1) scale(.65)">{light}</g>;
}

function picture(sky: Hour["sky"], light: ReactNode): ReactNode {
  switch (sky) {
    case "clear":
      return light;
    case "partly_cloudy":
      return <>{behind(light)}{cloud}</>;
    case "cloudy":
      return cloud;
    case "fog":
      return <path className="sky-fog" d="M6 11h20M4 16h18M10 21h18M6 26h14" />;
    case "rain":
      return <>{high}<path className="sky-rain" d="M11 23l-1.5 5M17 23l-1.5 5M23 23l-1.5 5" /></>;
    case "snow":
      return <>{high}<path className="sky-snow" d="M10 24h0M16 24h0M22 24h0M13 28.500h0M19 28.500h0" /></>;
    case "thunderstorm":
      return <>{high}<path className="sky-bolt" d="M17 19l-4 6h4l-2 5 6-7h-4l2-4z" /></>;
  }
}

export function SkyIcon({ sky, isDay, label }: { sky: Hour["sky"]; isDay: boolean; label: string }) {
  return (
    <svg className="sky" viewBox="0 0 32 32" role="img" aria-label={label}>
      <title>{label}</title>
      {picture(sky, isDay ? sun : moon)}
    </svg>
  );
}
