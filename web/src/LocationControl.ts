import { type IControl, type Map as MapLibre, Marker } from "maplibre-gl";
import type { UiText } from "./api/client";

const ZOOM = 9; // shows the surroundings within about an hour's drive
const TIMEOUT_MS = 10_000;
const MAX_AGE_MS = 60_000;

/**
 * Marks the own location and moves the map there on every tap. MapLibre's GeolocateControl
 * disables its button for good, without a word, once the browser denies the location.
 */
export class LocationControl implements IControl {
  private readonly container = document.createElement("div");
  private readonly message = document.createElement("p");
  private readonly marker: Marker;
  private map: MapLibre | undefined;

  constructor(private readonly text: UiText) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "maplibregl-ctrl-geolocate";
    button.title = text.my_location;
    button.ariaLabel = text.my_location;
    button.innerHTML = '<span class="maplibregl-ctrl-icon" aria-hidden="true"></span>';
    button.addEventListener("click", () => this.locate(button));
    this.message.className = "location-message";
    this.message.role = "status";
    this.container.className = "maplibregl-ctrl maplibregl-ctrl-group location";
    this.container.append(button, this.message);
    const dot = document.createElement("div");
    dot.className = "maplibregl-user-location-dot";
    this.marker = new Marker({ element: dot });
  }

  onAdd(map: MapLibre): HTMLElement {
    this.map = map;
    map.on("movestart", this.clearMessage);
    return this.container;
  }

  onRemove(): void {
    this.map?.off("movestart", this.clearMessage);
    this.marker.remove();
    this.container.remove();
    this.map = undefined;
  }

  private readonly clearMessage = (): void => {
    this.message.textContent = "";
  };

  private locate(button: HTMLButtonElement): void {
    this.clearMessage();
    button.classList.add("maplibregl-ctrl-geolocate-waiting");
    const done = () => button.classList.remove("maplibregl-ctrl-geolocate-waiting");
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        done();
        if (!this.map) return;
        const center: [number, number] = [coords.longitude, coords.latitude];
        this.marker.setLngLat(center).addTo(this.map);
        this.map.flyTo({ center, zoom: ZOOM });
      },
      ({ code, PERMISSION_DENIED }) => {
        done();
        this.message.textContent =
          code === PERMISSION_DENIED ? this.text.my_location_denied : this.text.my_location_failed;
      },
      { timeout: TIMEOUT_MS, maximumAge: MAX_AGE_MS },
    );
  }
}
