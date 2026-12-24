// Builds a postcard from the page's <template>. Uses textContent, never innerHTML,
// because notes and addresses are untrusted text.
export function buildPostcard({ street, area, note, stamp }) {
  const card = document.getElementById("postcard-template").content.cloneNode(true);
  card.querySelector("[data-street]").textContent = street;
  card.querySelector("[data-area]").textContent = area;
  card.querySelector("[data-note]").textContent = note;
  card.querySelector("[data-stamp] img").src = stamp.url;
  const mark = card.querySelector("[data-stamp] circle");
  mark.setAttribute("cx", stamp.x);
  mark.setAttribute("cy", stamp.y);
  return card;
}
