# Flight search (later use case)

Status: idea and research notes, 2026-12-07. Not scheduled. Captures the
original discussion so it survives outside the chat it came from. The weather
map ([concept](concept.md)) comes first; this builds on its weather scoring.

## 1. Problem

I book holidays short-notice, usually via Skyscanner, and I am flexible on:

- **destination** (anywhere that fits price and weather),
- **dates** (a few days earlier or later, outbound and return),
- **departure airport** (others within a few hours by car).

Skyscanner's "Everywhere" search (sorted by price: countries, then cities)
falls short:

- No combined flexibility over dates *and* departure airports.
- Prices per country/city are indicative only; real fares deviate both up and
  down.
- Results include impractical connections, for example three stops and an
  airport change without transfer for a few hours of direct flight time.
- No destination weather.

## 2. What the product should do

Search all combinations of departure airports, date shifts and destinations;
verify real prices; score each option against personal preferences; show a
ranked list with price **and** weather, so the user decides whether a place is
worth it at that price and weather.

### Preferences (configurable per user)

| Preference | My values |
| --- | --- |
| Temperature | ideal 24 °C, minimum 16 °C, above 32 °C too hot |
| Precipitation | none if possible |
| Wind | no storm or strong wind |
| Cloud | as little as possible: calm, warm weather with blue sky |
| Stops | maximum depends on the saving (see cost model) |
| Departure | airports reachable by car within N hours |
| Date flexibility | ±n days outbound and return |

### Cost model

Comparable total cost per option:

```text
total = ticket price
      + ground cost to departure airport (fuel/tolls or train, parking)
      + extra travel hours × value of time (€/h, e.g. own hourly wage)
      + penalty per stop and for airport changes
```

Value of time answers "how many extra hours am I willing to travel per € saved".
Hard filters remove impractical itineraries (too many stops, airport change
without transfer, very long layovers).

### Additional destination info (lower priority)

- Nature and landscape: the user judges best; show as extra info for unknown
  places.
- Things to do: sightseeing, nature, culture.
- Safety: crime, diseases, war or political unrest, venomous animals (for
  example from official travel advisories).

## 3. Existing products (checked 2026-12-07)

| Product | Has | Lacks |
| --- | --- | --- |
| Skyscanner Everywhere, Kiwi Anywhere, Google Flights Explore | Open destination, price map | Combined date/airport flexibility, verified prices, weather |
| Kayak Explore | Open destination, nearby airports, ±3 days, weather shown as info | Weather not a filter or score; no ground cost or value of time |
| Google Flight Deals, KAYAK.ai | Natural-language search ("warm, direct from X") | Inconsistent results in reviews; no stable preferences or transparent scoring |
| Skye (startup) | Cheapest dates, live weather, booking in one chat | Limited to tracked routes; no independent reviews found |
| Going.com, Urlaubspiraten | Curated deals (Going.com as paid subscription) | Same deals for everyone, not personal |

Gap: transparent **total-cost score**, **weather as score and filter**, and
**live-verified prices with practical-itinerary filters**.

## 4. Market assessment

- Real but small niche: flexible short-notice travellers (remote workers,
  couples without school-age children, retirees, people near several
  airports, for example in DACH or Benelux border regions).
- Low willingness to pay in consumer travel; revenue mostly affiliate
  commission, small per booking.
- Subscriptions can work when value is tangible: Going.com charges roughly
  50–200 USD per year.
- Risk: Google or Kayak could add weather scoring quickly; the edge is
  personalization and transparent scoring, not data access.
- Most promising entry: a **personal alert service** ("next weekend: 24 °C and
  89 € from Memmingen") instead of a full search engine. Needs far fewer live
  queries and is cheap to validate (landing page, waitlist, manual alerts).
- Verdict: worth building for personal use; as a product a side project, not
  a venture-scale business.

## 5. Technical approach

### Flight data (the hard part)

| Source | Use | Caveat |
| --- | --- | --- |
| Skyscanner API | — | Partner program only; apply if the project grows |
| Kiwi Tequila | — | Rarely accepts new users |
| Amadeus Self-Service | Search and pricing | Future uncertain; check status |
| Travelpayouts / Aviasales | Cached prices for pre-filtering | Not live; free |
| Duffel | Live offers and booking | Only airlines that support NDC |

### No scraping

Only official APIs. No calls to the private APIs behind flight search websites
(Skyscanner, Google Flights, airline sites), no third-party scraping services
(for example SerpAPI), no bot-protection workarounds.

Reasons: the terms of these sites forbid automated access; their price data
is their product, licensed to partners; they actively block bots, so a
scraper is unreliable by design; EU database rights add legal risk; and the
repository is public. See [AGENTS.md](../AGENTS.md).

### Search strategy

The search space explodes: 5 airports × 7 outbound days × 7 return days × 200
destinations ≈ 50,000 searches. Stages:

1. **Pre-filter** with cached prices (Travelpayouts) and weather scores.
2. **Hand off via deep links** (first version): for the top candidates,
   generate prefilled search URLs on Skyscanner or Google Flights (departure
   airport, destination, dates). The user opens the link and sees the real
   price as in any normal search. Sunward does the combinatorial search and
   weather scoring; only the final price check is a click.
3. **Verify live** (later): replace the deep-link step with live offers for
   the top 20–50 candidates (Duffel or similar), then apply itinerary filters
   and the cost model automatically.

### Weather

- Forecast for departures within ~10 days (Open-Meteo, as in the map).
- Climatology (historical averages for the travel dates) beyond that.
- Score against preferences with the same daily weather model as the map
  (sunshine share of daylight, tmax, precipitation, wind, cloud).

### Reuse from Sunward

Core is shared: score weather per place and day against preferences. Only the
"getting there" layer differs:

| | Weekend map | Flights |
| --- | --- | --- |
| Transport | Car, radius ~3 h | Flight + drive to airport |
| Horizon | Forecast 1–3 days | Forecast or climatology |
| Cost | Drive time | Total cost model above |

## 6. Open questions

- Which flight data source is available to a private developer today?
- Climatology source and resolution for destinations worldwide.
- Safety data source (official travel advisories via API?).
- Alerts first or interactive search first?
