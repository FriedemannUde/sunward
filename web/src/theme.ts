/**
 * Marker color by share of possible sunshine: a continuous ramp, so similar values look
 * alike and only real differences stand out. Interpolated linearly in RGB, as MapLibre does.
 */
export const SUN_RAMP: [share: number, color: string][] = [
  [0, "#3b4553"],
  [0.25, "#6c7581"],
  [0.5, "#b98b30"],
  [0.75, "#eaa93c"],
  [1, "#ffd866"],
];
/** From this share on, marker text is dark for contrast. */
export const DARK_TEXT_FROM = 0.4;
export const LIGHT_TEXT = "#f4f6f8";
export const DARK_TEXT = "#1b2129";
export const ACCENT = "#ffc94d";
export const SURFACE = "#1b2129";

function rgb(hex: string): number[] {
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
}

export function sunColor(share: number): string {
  const s = Math.min(Math.max(share, 0), 1);
  const upper = SUN_RAMP.findIndex(([at]) => at >= s);
  if (upper <= 0) return SUN_RAMP[0][1];
  const [a, from] = SUN_RAMP[upper - 1];
  const [b, to] = SUN_RAMP[upper];
  const t = (s - a) / (b - a);
  const [c0, c1] = [rgb(from), rgb(to)];
  return `rgb(${c0.map((v, i) => Math.round(v + (c1[i] - v) * t)).join(" ")})`;
}
