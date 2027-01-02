import { type KeyboardEvent, useMemo, useRef, useState } from "react";
import type { RatedPlace } from "./api/client";
import { searchPlaces } from "./search";
import type { Formatter } from "./text";
import { sunColor } from "./theme";

type Props = {
  format: Formatter;
  places: RatedPlace[];
  onPick: (rated: RatedPlace) => void;
};

export function PlaceSearch({ format, places, onPick }: Props) {
  const { text } = format;
  const input = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const [focused, setFocused] = useState(false);
  const results = useMemo(() => searchPlaces(places, query), [places, query]);
  const open = focused && query.trim() !== "";

  function search(value: string): void {
    setQuery(value);
    setActive(0);
  }

  function pick(rated: RatedPlace | undefined): void {
    if (!rated) return;
    search("");
    input.current?.blur(); // closes the keyboard of a phone
    onPick(rated);
  }

  function onKeyDown(e: KeyboardEvent): void {
    const step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (step && results.length) {
      e.preventDefault();
      setActive((active + step + results.length) % results.length);
    } else if (e.key === "Escape") {
      search("");
    }
  }

  return (
    <form
      className="search"
      role="search"
      onSubmit={(e) => {
        e.preventDefault();
        pick(results[active]);
      }}
    >
      <input
        ref={input}
        type="search"
        enterKeyHint="search"
        // The results are the only suggestions: no saved entries, corrections or completions.
        name="search"
        autoComplete="off"
        autoCorrect="off"
        autoCapitalize="off"
        spellCheck={false}
        {...{ writingsuggestions: "false" }} // not yet in React's types
        value={query}
        placeholder={text.search}
        aria-label={text.search}
        role="combobox"
        aria-expanded={open}
        aria-controls="search-results"
        aria-activedescendant={open && results.length ? `search-result-${active}` : undefined}
        onChange={(e) => search(e.target.value)}
        onKeyDown={onKeyDown}
        onFocus={() => setFocused(true)}
        onBlur={() => setFocused(false)}
      />
      {open && (
        // Keeps the focus in the field, so the list is still open when the click arrives.
        <div className="search-results" onMouseDown={(e) => e.preventDefault()}>
          <ul id="search-results" role="listbox" aria-label={text.search}>
            {results.map((rated, i) => (
              <li
                key={rated.place.id}
                id={`search-result-${i}`}
                role="option"
                aria-selected={i === active}
                onMouseEnter={() => setActive(i)}
                onClick={() => pick(rated)}
              >
                <span className="search-dot" style={{ background: sunColor(rated.sun_share) }} />
                <span>
                  <strong>{rated.place.name}</strong>
                  <small className="muted">{format.location(rated)}</small>
                </span>
                <span className="sun">{format.number(rated.weather.sunshine_h)} h</span>
              </li>
            ))}
          </ul>
          {results.length === 0 && <p className="muted">{text.search_empty}</p>}
        </div>
      )}
    </form>
  );
}
