const saveForm = document.getElementById("save-form");
const saveButton = saveForm.querySelector("button");
const saveStatus = document.getElementById("save-status");

document.getElementById("logout").addEventListener("submit", (event) => {
  if (!confirm("Are you sure you want to log out?")) {
    event.preventDefault();
  }
});

saveForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  saveButton.disabled = true;
  showStatus("Finding your location…");
  try {
    const { coords } = await getPosition();
    showStatus("Saving…");
    addToList(await saveLocation(coords));
    saveForm.reset();
    showStatus("Location saved.");
  } catch (error) {
    showStatus(error.message, true);
  } finally {
    saveButton.disabled = false;
  }
});

function showStatus(message, isError = false) {
  saveStatus.textContent = message;
  saveStatus.classList.toggle("field-error", isError);
}

function getPosition() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error("Your browser can't share its location."));
      return;
    }
    navigator.geolocation.getCurrentPosition(
      resolve,
      (error) =>
        reject(
          new Error(
            error.code === error.PERMISSION_DENIED
              ? "Please allow location access for this site, then try again."
              : "We couldn't find your location. Please try again.",
          ),
        ),
      { enableHighAccuracy: true, timeout: 20000 },
    );
  });
}

async function saveLocation({ latitude, longitude }) {
  let response;
  try {
    response = await fetch(saveForm.action, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": saveForm.dataset.csrfToken,
      },
      body: JSON.stringify({ latitude, longitude, note: saveForm.elements.note.value }),
    });
  } catch {
    throw new Error("We couldn't reach the server. Please check your connection.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error ?? "Something went wrong. Please try again.");
  }
  return data;
}

// textContent, never innerHTML: notes and addresses are untrusted text.
function addToList({ location, note, delete_url: deleteUrl }) {
  const item = document.getElementById("address-template").content.cloneNode(true);
  item.querySelector("[data-location]").textContent = location;
  item.querySelector("[data-note]").textContent = note;
  item.querySelector("[data-note-row]").hidden = !note;
  item.querySelector("form").action = deleteUrl;
  document.getElementById("address-list").append(item);
}
