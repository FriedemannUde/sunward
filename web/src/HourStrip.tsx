import { useLayoutEffect, useRef } from "react";
import type { Hour } from "./api/client";
import { SkyIcon } from "./SkyIcon";
import { fill, type Formatter } from "./text";

/** First hour in view on other days than today; the night before it is a scroll away. */
const MORNING = 7;

type Props = {
  format: Formatter;
  date: string;
  /** Undefined while loading; the strip keeps its height. */
  hours: Hour[] | undefined;
};

export function HourStrip({ format, date, hours }: Props) {
  const { text } = format;
  const list = useRef<HTMLOListElement>(null);
  const now = new Date();
  const current = now.toLocaleDateString("sv-SE") === date ? now.getHours() : null;

  useLayoutEffect(() => {
    const first = list.current?.children[current ?? MORNING] as HTMLElement | undefined;
    if (first) list.current!.scrollLeft = first.offsetLeft;
  }, [hours]);

  return (
    <section className="hours">
      <h3>{text.hours_title}</h3>
      <ol ref={list} tabIndex={0} aria-label={text.hours_title}>
        {hours?.map((h, i) => (
          <li key={i} className={i === current ? "current" : ""}>
            <span className="muted">{fill(text.hour, { hour: String(i).padStart(2, "0") })}</span>
            <SkyIcon sky={h.sky} isDay={h.is_day} label={text.sky[h.sky]} />
            <strong>{h.temperature_c}°</strong>
            <span className="rain">
              {h.precipitation_mm > 0 ? `${format.number(h.precipitation_mm)} mm` : "–"}
            </span>
            <span className="muted">{h.cloud_cover_pct} %</span>
          </li>
        ))}
      </ol>
      <p className="muted">{text.hours_explained}</p>
    </section>
  );
}
