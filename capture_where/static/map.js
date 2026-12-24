import { buildPostcard } from "./postcard.js";

const points = JSON.parse(document.getElementById("map-points").textContent);
const map = L.map("map");

L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution:
    '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
}).addTo(map);

// Pins only get their elements once the map has a view.
map.fitBounds(
  points.map((point) => [point.latitude, point.longitude]),
  { padding: [40, 40], maxZoom: 16 },
);

for (const point of points) {
  const marker = L.marker([point.latitude, point.longitude], {
    icon: L.divIcon({ className: "map-mark", iconSize: [30, 30] }),
    title: point.street,
    riseOnHover: true,
  }).addTo(map);
  marker.getElement().setAttribute("aria-label", point.street);

  const popup = document.createElement("div");
  popup.append(buildPostcard(point));
  marker.bindPopup(popup, { minWidth: 260, maxWidth: 300, offset: [0, -8] });
}
