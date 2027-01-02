# Sunward concept

What Sunward is for and what it does. Together with the
[architecture](architecture.md), a new contributor (human or agent) needs no
other context.

## 1. Why

Where in the Alps does the sun shine on Saturday, within a few hours' drive from
Munich? Answering that means clicking through ten places one by one in a weather
app.

## 2. Problem with existing tools

| Tool | Gap |
| --- | --- |
| wetter.com, bergfex, Apple Weather | One place at a time; slow; no comparison across a region |
| Apple Weather | Day icon = worst weather of the day (a short shower makes a sunny day "rain") |
| kachelmannwetter model maps | Data is there, but the UI is complex and unclear (for example sunshine accumulated over several days); small embedded map |
| meteoblue where2go | Shows only one "best area" polygon; too coarse (it marked the whole region as best while Munich was in fog and Garmisch had 7 h of sun) |
| Sunify, Sunspot, SunOnly, Sunfinder | Ranking or yes/no output without values; Sunify found "no sunny places" within 100 miles of Munich on a day with 7 h of sun in Garmisch |
| Windy, Ventusky | Hourly layers; no daily summary per place |

Gap: **daily values per place on a fast, zoomable map**, clustered so that a
region can be scanned at a glance.

## 3. Scope

### Weather map

- Pick a day (today + 6). See per place: sunshine hours, maximum temperature,
  precipitation, gusts.
- Dark relief map with German names of places and lakes, readable without knowing the
  mountains.
- Search for a place or peak: selects it and zooms to it.
- Clustering by distance; splits on zoom.
- Own location on the map, on request.
- Route to the selected place in Google Maps, with the drive time in current traffic.
- Hours of the selected place and day: sky, temperature, precipitation, cloud cover.
- Works in desktop and mobile browsers.

### Planned

- Clustering by weather similarity (see §6).
- Satellite layer; a colored sunshine field.
- Drive time in the place details, from a routing service.
- Short daily summary written by an LLM.
- Installable as PWA.
- Flights to sunny destinations.
- Native app (Expo) in the App Store.
- i18n with AI-assisted translations.
- Accounts, saved preferences, alerts ("Saturday: 7 h sun 1 h from you").

### Non-goals

- Phenomenon-specific logic (fog, föhn, fronts). Rate and cluster on daily
  values only. Temperature inversion is a motivating example, nothing more.
- A list of the sunniest places. The map answers that from where you are, and a list by
  drive time is only as good as its drive times.
- Hourly values on the map. They detail a place once it is
  selected; comparing places stays a matter of daily values.

## 4. UX

Dark UI, single amber accent, Inter + Space Grotesk
([screenshot](assets/map.png)).

- **Single place marker:** colored disc with sunshine hours ("8"), label with
  name and "max° · note".
- **Cluster marker:** disc with mean sunshine hours, a count badge and the name of its
  most populous place, so the map names a region at every zoom. Details (number of
  places, sunshine range, temperature range) appear **on hover** (tap on mobile);
  always visible, they clutter the map.
- **Labels** move around the discs or give way. Lakes come before places, since many
  people find their way by them.
- **Search:** above the panel, on the phone above the map. Results show elevation and
  distance to the nearest larger town, which tells equal names apart. Choosing one
  selects the place and zooms in until it stands alone; a tap on the map only selects.
- **Zoom:** trackpad pinch, mouse wheel, double click, +/− buttons; clicking a
  cluster zooms into it. Use the map library's native gestures.
- **Compass:** turns the map back to north and straightens it.
- **Own location:** a tap marks it and moves the map there. If the browser denies it, a
  message says so, and the button keeps working.
- **Color scale:** a continuous ramp by *share of possible sunshine*
  (`sunshine_duration / daylight_duration`), from slate (0 %) through grey and
  amber to light yellow (100 %). Similar values look alike; steps would make
  3 h and 4 h look like night and day. The legend shows the hours for the
  selected day (December ≈ 8.5 h possible at 47.5° N, June ≈ 15 h).
- **Note per place**, derived in this order: precipitation ≥ 1 mm → "Regen /
  Schnee x mm"; gusts ≥ 60 km/h → "Böen x km/h"; sun ≥ 70 % → "sonnig";
  sun < 1 h → "trüb"; else "wechselhaft". Never derived from the daily weather
  code (see §9).
- **Left panel:** day title, then what the numbers mean, or the details of the selected
  place. It ends with a feedback link to Instagram, which needs neither a form nor a server.
- **Route:** the place details link to the directions in Google Maps, which know the
  traffic and need neither a key nor a server. The start is free text, kept in the browser;
  without one the route begins at the own location. The destination are the coordinates,
  since names are ambiguous; for a peak Google Maps leads to the nearest point by road.
- **Hours:** the place details end with a strip of 24 hours to scroll sideways. It
  starts at the current hour today and at 7:00 on other days. The symbol follows
  the amounts below it ([architecture](architecture.md#hourly-values)).
- **Bottom strip:** seven days, each with the sunshine of its sunniest place.
- **Phone:** map and day strip fill the screen, starting with the middle of the
  region instead of all of it. The panel follows on scrolling, by swiping the strip,
  since a swipe on the map moves the map. Tapping a place scrolls its details into
  view. No zoom buttons; the legend is one line above the map that says
  what the numbers are.
- UI language German. Strings in one module for later i18n.

## 5. Domain model

```text
Place        id, name, lat, lon, elevation_m, kind (town | peak | station),
             population, country_code, source_id
DailyWeather place_id, date, sunshine_h, daylight_h, tmax_c, tmin_c,
             precipitation_mm, precipitation_h, gust_max_kmh
HourlyWeather place_id, date, per hour: temperature_c, cloud_cover_pct,
             precipitation_mm, weather_code, is_day
ForecastRun  model, reference_model, reference_run, fetched_at
DayWeather   date, run, weather[]: days/{date}/weather.json
DayHours     date, run, hours[]: days/{date}/hours.json
DayIndex     run, dates, ingest (times, places, requests per source):
             days/index.json
Day          DayWeather joined with places.json, for rating and clustering
RatedPlace   place, landmark (nearest larger town, distance), weather, sun share, note
DaySummary   date, sunshine of the sunniest place, its sun share
ClusterTree  date, nodes[] (id, children, centroid, count, sun_mean/min/max,
             tmax_min/max, wet, merge_distance)
```

Stored precision (rounded half away from zero in the models): whole numbers for
temperatures, gusts, cloud cover, precipitation hours and elevation; 0.1 for sunshine (shown
as cluster means, so places match), daylight (legend, share denominator) and
precipitation (1 mm threshold); 4 decimals (~11 m) for coordinates.

## 6. Clustering

Planned; the map clusters by distance only.

Goal: neighbouring places merge only if their weather is similar, so a region
with a sharp boundary (cloud edge, rain band, fog top) splits into separate
clusters as soon as there is room on screen.

1. Server builds one **merge tree per day** (agglomerative, greedy): repeatedly
   merge the closest pair of clusters (centroid distance in Web Mercator units
   at zoom 0) that satisfies all similarity constraints of the *merged* cluster:
   - sunshine span ≤ 2 h (candidate: ≤ 25 % of daylight),
   - tmax span ≤ 6 °C,
   - same wet class (precipitation ≥ 1 mm or not).
   Store each node's merge distance; enforce monotonic distances
   (`parent ≥ max(children)`).
2. Client cuts the tree for the current zoom: threshold = `R_px / scale(zoom)`
   with `R_px ≈ 90`. Show nodes whose merge distance ≤ threshold and whose
   parent's > threshold. Recompute only on zoom change, not on pan.
3. Light collision avoidance in screen space for overlapping markers.

Thresholds are configuration, covered by unit tests with synthetic data (for
example two groups of places 10 km apart with 7 h vs 1 h of sun must never
merge).

The tree is built on the server: naive agglomeration is O(n³), fine for a
hundred places, too slow in a client for thousands.

## 7. Data sources

| Need | Source | Notes |
| --- | --- | --- |
| Forecast | Open-Meteo `/v1/forecast`, daily and hourly; daily sunshine and precipitation from hourly values | Free for non-commercial use; commercial needs a paid plan. Multi-location requests; limit ~600 location-calls/min |
| Models | Open-Meteo best match (DWD ICON-D2/ICON-EU in the region) | Later: compare models (ICON-D2, MeteoSwiss ICON-CH, ECMWF) |
| Places | GeoNames `cities500` + curated peaks and resorts, filtered by region ([catalogue](architecture.md#place-catalogue)) | CC BY 4.0 |
| Base map | OpenFreeMap vector tiles | No key |
| Relief | Mapterhorn elevation tiles | No key |
| Satellite (planned) | MapTiler (free key) | |
| Drive time (planned) | openrouteservice matrix (free key) | Without live traffic. Up to 3,500 routes per request, so one request covers a start location; 500 requests a day |
| Observations (evaluation) | DWD open data, station sunshine duration | To measure forecast quality, see §10 |
| Summary text | Claude API (small, fast model) | Strict schema; only supplied values |

## 8. Architecture

See [architecture.md](architecture.md): stack, cloud, data pipeline, CLI and
API.

## 9. Data pitfalls

- Open-Meteo answers bursts of ~1,100 locations with HTTP 429. Batch ≤ 110
  locations, pause, retry with back-off, cache per place and model run.
- The daily `weather_code` is the most severe code of the day: a
  mostly dry, overcast day in Munich got code 77 (snow grains). Never use it for
  icons or notes.
- The hourly `weather_code` can contradict the amounts of the same hour, since
  `best_match` blends models per variable: dry codes with measurable precipitation
  and the reverse.
- Hourly precipitation is the sum of the hour *before* the time stamp;
  temperature and cloud cover apply at the time stamp.
- Absolute sunshine hours mislead across seasons; normalize by daylight.
- Forecasts can miss: on one day the model gave Munich 3.0 h of sun while it
  stayed foggy all day; Garmisch 7.5 h matched. Forecast quality must be
  measured, not assumed.
- Open-Meteo's `sunshine_duration` counts winter hours under full overcast as
  sunny: with the sun low, a few W/m² of direct radiation pass its 120 W/m²
  direct-normal threshold. It gave Kitzbühel 5.2 h (ICON) and 8.0 h (GFS)
  at 74–100 % cloud cover. Sunshine is therefore derived per hour
  ([architecture](architecture.md#sunshine)).
- Models disagree days ahead: for the same day ICON gave Landeck 6 h of sun,
  the UK Met Office model 0 h.
- A 0.2° grid is enough for the colored field; markers need real places.

## 10. Plans

1. **Value.** Similarity clustering, satellite layer, drive times, sunshine
   field, LLM summary (Claude API) with
   an evaluation set; forecast vs DWD observation check, which has to store the
   forecasts it compares, since the [data ledger](architecture.md#data-ledger)
   holds only the current one.
2. **App (optional).** Expo app to TestFlight.

## 11. Open questions

- Region: the map covers the northern Alps and foreland (lon 8.9–13.9, lat
  46.75–48.85, towns ≥ 500). The whole Alps (~13,600 places) needs a paid
  Open-Meteo plan or fewer places ([ingest](architecture.md#ingest)).
- Cluster similarity thresholds: absolute (2 h) or relative to daylight?
- Drive times from where? For fixed start locations a workflow can compute them like the
  forecast, and visitors still only read files. Any start location needs a request per
  visitor, with a key that is public on a static site.
