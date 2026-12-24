const points = JSON.parse(document.getElementById("map-points").textContent);
const map = L.map("map");

L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution:
    '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
}).addTo(map);

for (const point of points) {
  L.marker([point.latitude, point.longitude], { title: point.location, alt: point.location })
    .bindPopup(popupContent(point))
    .addTo(map);
}
map.fitBounds(
  points.map((point) => [point.latitude, point.longitude]),
  { padding: [40, 40], maxZoom: 16 },
);

// Built from text nodes, because Leaflet treats strings as HTML and notes are untrusted.
function popupContent({ location, note }) {
  const content = document.createElement("div");
  const address = document.createElement("strong");
  address.textContent = location;
  content.append(address);
  if (note) {
    const text = document.createElement("p");
    text.textContent = note;
    content.append(text);
  }
  return content;
}
