const pageLimit = 8;
const cities = ["Bengaluru", "Chennai", "Hyderabad", "Pune", "Mumbai", "Goa"];
const imageCities = new Set(["bengaluru", "chennai", "hyderabad", "pune", "mumbai", "goa"]);
let currentOrigin = "";
let currentDestination = "";
let currentMaxFare = "";
let currentPage = 1;
let totalPages = 0;
let currentTrip = null;
let chosenSeats = [];
let suggestionTimer = null;
let suggestionRequest = 0;
const tripsById = new Map();

function setMessage(text) {
  document.getElementById("message").textContent = text;
}

function appendTextElement(parent, tagName, className, text) {
  const element = document.createElement(tagName);
  if (className) {
    element.className = className;
  }
  element.textContent = text;
  parent.appendChild(element);
  return element;
}

function getCityImagePath(cityName, variantIndex = 0) {
  let city = typeof cityName === "string" ? cityName.trim().toLowerCase() : "";
  if (!imageCities.has(city)) {
    city = "bengaluru";
  }
  const suffixes = ["", "1", "2", "3"];
  const suffix = suffixes[Math.abs(Number(variantIndex) || 0) % suffixes.length];
  return `./images/${city}${suffix}.jpg`;
}

function renderTrips(items) {
  const tripList = document.getElementById("trip-list");
  tripList.replaceChildren();
  tripsById.clear();

  if (!Array.isArray(items) || items.length === 0) {
    appendTextElement(tripList, "p", "empty", "No trips found");
    return;
  }

  items.forEach((trip) => {
    const card = document.createElement("article");
    card.className = "trip-card";

    const banner = document.createElement("div");
    banner.className = "trip-banner";
    const bannerImage = document.createElement("img");
    bannerImage.className = "trip-banner-img";
    bannerImage.src = getCityImagePath(trip.destination, trip.id);
    bannerImage.alt = `${trip.destination} destination view`;
    bannerImage.loading = "lazy";
    banner.appendChild(bannerImage);
    appendTextElement(banner, "span", "bus-badge", trip.bus_type);
    card.appendChild(banner);

    const body = document.createElement("div");
    body.className = "trip-body";
    appendTextElement(body, "h3", "", `${trip.origin} to ${trip.destination}`);
    appendTextElement(body, "p", "trip-operator", trip.operator);
    appendTextElement(body, "p", "", trip.departure_at);

    const meta = document.createElement("div");
    meta.className = "trip-meta";
    appendTextElement(meta, "p", "trip-fare", `₹${trip.fare_inr}`);
    appendTextElement(meta, "p", "trip-seats", `${trip.seats_left} seats left`);
    body.appendChild(meta);

    const button = document.createElement("button");
    button.type = "button";
    button.className = "book-btn";
    button.textContent = "Choose seats";
    button.setAttribute("data-trip-id", String(trip.id));
    body.appendChild(button);
    card.appendChild(body);
    tripList.appendChild(card);
    tripsById.set(String(trip.id), trip);
  });
}

function renderPagination(total) {
  const pagination = document.getElementById("pagination");
  pagination.replaceChildren();
  totalPages = Math.ceil(Number(total || 0) / pageLimit);

  if (totalPages <= 1) {
    return;
  }

  const addPageButton = (label, page, options = {}) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `page-btn${options.active ? " active" : ""}`;
    button.textContent = label;
    button.disabled = Boolean(options.disabled);
    if (options.active) {
      button.setAttribute("aria-current", "page");
    }
    button.setAttribute("data-page", String(page));
    pagination.appendChild(button);
  };

  addPageButton("Prev", currentPage - 1, { disabled: currentPage === 1 });
  for (let page = 1; page <= totalPages; page += 1) {
    addPageButton(String(page), page, { active: page === currentPage });
  }
  addPageButton("Next", currentPage + 1, { disabled: currentPage === totalPages });
}

function loadTrips(updateMessage = true) {
  return fetchTrips({
    origin: currentOrigin,
    destination: currentDestination,
    max_fare: currentMaxFare,
    page: currentPage,
    limit: pageLimit,
  })
    .then(({ ok, data }) => {
      if (!ok) {
        if (updateMessage) {
          setMessage(typeof data.detail === "string" ? data.detail : "Request failed");
        } else {
          console.error("Could not refresh trips after booking", data);
        }
        return;
      }

      renderTrips(data.items);
      renderPagination(data.total);
      if (updateMessage) {
        setMessage(`${data.total} trips found`);
      }
    })
    .catch((error) => {
      if (updateMessage) {
        setMessage("Could not reach SeatDesk");
      } else {
        console.error("Could not refresh trips after booking", error);
      }
    });
}

function syncAuthUI() {
  const token = localStorage.getItem("seatdesk_token");
  const email = localStorage.getItem("seatdesk_email");
  const isSignedIn = Boolean(token && email);
  const loginForm = document.getElementById("login-form");
  const userSession = document.getElementById("user-session");

  loginForm.hidden = isSignedIn;
  userSession.hidden = !isSignedIn;
  document.getElementById("user-email-badge").textContent = isSignedIn ? email : "";
}

function closeOriginSuggestions() {
  const list = document.getElementById("origin-suggestions");
  list.replaceChildren();
  list.hidden = true;
  document.getElementById("origin").setAttribute("aria-expanded", "false");
}

function localCityMatches(text) {
  const query = text.trim().toLocaleLowerCase();
  if (!query) {
    return [];
  }
  return cities.filter((city) => city.toLocaleLowerCase().includes(query));
}

function normalizeAiSuggestions(data) {
  const items = Array.isArray(data)
    ? data
    : data.suggestions || data.matches || data.results || data.items || data.trips || [];
  if (!Array.isArray(items)) {
    return [];
  }

  const suggestions = items
    .map((item) => {
      if (typeof item === "string") {
        return item.trim();
      }
      if (item && typeof item === "object") {
        const value = item.city || item.origin || item.name || item.text || item.label;
        return typeof value === "string" ? value.trim() : "";
      }
      return "";
    })
    .filter(Boolean);
  const parsedOrigin = data && data.parsed && typeof data.parsed.origin === "string"
    ? data.parsed.origin.trim()
    : "";
  return parsedOrigin ? [parsedOrigin, ...suggestions] : suggestions;
}

function renderOriginSuggestions(text, localMatches, aiMatches = []) {
  const list = document.getElementById("origin-suggestions");
  list.replaceChildren();

  const options = [];
  const seen = new Set();
  localMatches.forEach((city) => {
    const key = city.toLocaleLowerCase();
    if (!seen.has(key)) {
      seen.add(key);
      options.push({ label: city, ai: false });
    }
  });
  aiMatches.forEach((city) => {
    const key = city.toLocaleLowerCase();
    if (!seen.has(key)) {
      seen.add(key);
      options.push({ label: city, ai: true });
    }
  });

  if (options.length === 0 || !text.trim()) {
    closeOriginSuggestions();
    return;
  }

  options.forEach((option) => {
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "suggestion-option";
    button.setAttribute("data-city", option.label);
    appendTextElement(button, "span", "", option.label);
    if (option.ai) {
      appendTextElement(button, "span", "ai-match-tag", "AI Match");
    }
    item.appendChild(button);
    list.appendChild(item);
  });

  list.hidden = false;
  document.getElementById("origin").setAttribute("aria-expanded", "true");
}

function updateOriginSuggestions(text) {
  const requestId = ++suggestionRequest;
  const matches = localCityMatches(text);
  renderOriginSuggestions(text, matches);

  if (!text.trim()) {
    return;
  }

  fetchAiOriginSuggestions(text)
    .then(({ ok, data }) => {
      if (requestId !== suggestionRequest || document.getElementById("origin").value.trim() !== text.trim()) {
        return;
      }
      const aiMatches = ok ? normalizeAiSuggestions(data) : [];
      renderOriginSuggestions(text, matches, aiMatches);
      if (!ok) {
        setMessage("AI suggestions are unavailable right now.");
      }
    })
    .catch(() => {
      if (requestId !== suggestionRequest || document.getElementById("origin").value.trim() !== text.trim()) {
        return;
      }
      renderOriginSuggestions(text, matches);
      setMessage("AI suggestions are unavailable right now.");
    });
}

function rowLabel(index) {
  let number = index + 1;
  let label = "";
  while (number > 0) {
    number -= 1;
    label = String.fromCharCode(65 + (number % 26)) + label;
    number = Math.floor(number / 26);
  }
  return label;
}

function updateSeatSummary() {
  const selectedLabel = document.getElementById("selected-seat-label");
  const total = document.getElementById("selected-total");
  const confirmButton = document.getElementById("confirm-seat-btn");
  const fare = Number(currentTrip && currentTrip.fare_inr) || 0;
  selectedLabel.textContent = chosenSeats.length
    ? chosenSeats.join(", ")
    : "Select up to 6 seats";
  total.textContent = `₹${chosenSeats.length * fare}`;
  confirmButton.disabled = chosenSeats.length === 0;
}

function renderSeatGrid(trip) {
  const seatGrid = document.getElementById("seat-grid");
  seatGrid.replaceChildren();
  const providedTotal = Number(trip.total_seats);
  const providedLeft = Number(trip.seats_left);
  const totalSeats = Number.isFinite(providedTotal) && providedTotal > 0
    ? Math.floor(providedTotal)
    : Math.max(40, Number.isFinite(providedLeft) ? Math.floor(providedLeft) : 40);
  const seatsLeft = Number.isFinite(providedLeft)
    ? Math.max(0, Math.min(totalSeats, Math.floor(providedLeft)))
    : totalSeats;
  const bookedCount = totalSeats - seatsLeft;

  for (let start = 0; start < totalSeats; start += 4) {
    const row = document.createElement("div");
    row.className = "seat-row";
    const rowIndex = Math.floor(start / 4);

    for (let position = 0; position < 5; position += 1) {
      if (position === 2) {
        const aisle = document.createElement("span");
        aisle.className = "seat-aisle";
        aisle.setAttribute("aria-hidden", "true");
        row.appendChild(aisle);
        continue;
      }

      const seatNumber = position < 2 ? position + 1 : position;
      const seatIndex = start + seatNumber - 1;
      if (seatIndex >= totalSeats) {
        const placeholder = document.createElement("span");
        placeholder.className = "seat-aisle";
        placeholder.setAttribute("aria-hidden", "true");
        row.appendChild(placeholder);
        continue;
      }

      const seatName = `${rowLabel(rowIndex)}${seatNumber}`;
      const button = document.createElement("button");
      const isBooked = seatIndex < bookedCount;
      button.type = "button";
      button.className = `seat-box ${isBooked ? "booked" : "available"}`;
      button.textContent = seatName;
      button.setAttribute("data-seat", seatName);
      button.setAttribute("aria-label", `Seat ${seatName}${isBooked ? ", booked" : ", available"}`);
      button.disabled = isBooked;
      row.appendChild(button);
    }

    seatGrid.appendChild(row);
  }
}

function openSeatModal(trip) {
  currentTrip = trip;
  chosenSeats = [];
  document.getElementById("ticket-card").hidden = true;
  const destinationImage = document.getElementById("modal-destination-image");
  destinationImage.src = getCityImagePath(trip.destination, trip.id);
  destinationImage.alt = `${trip.destination} destination view`;
  document.getElementById("modal-trip-details").textContent =
    `${trip.origin} → ${trip.destination} · ${trip.operator} · ${trip.departure_at}`;
  renderSeatGrid(trip);
  updateSeatSummary();
  document.getElementById("seat-modal").hidden = false;
  document.body.classList.add("modal-open");
  document.getElementById("close-seat-modal").focus();
}

function closeSeatModal() {
  document.getElementById("seat-modal").hidden = true;
  document.body.classList.remove("modal-open");
  currentTrip = null;
  chosenSeats = [];
}

function showTicket(data) {
  const ticketCard = document.getElementById("ticket-card");
  const ticketAmount = data.amount_inr;
  document.getElementById("booking-id").textContent = `#${data.id}`;
  document.getElementById("ticket-route").textContent =
    `${currentTrip.origin} → ${currentTrip.destination}`;
  document.getElementById("ticket-departure").textContent = currentTrip.departure_at;
  document.getElementById("ticket-seats").textContent = chosenSeats.join(", ");
  document.getElementById("ticket-email").textContent =
    localStorage.getItem("seatdesk_email") || document.getElementById("email").value || "Passenger";
  document.getElementById("ticket-amount").textContent = `₹${ticketAmount}`;
  ticketCard.hidden = false;
}

document.addEventListener("DOMContentLoaded", () => {
  const savedTheme = localStorage.getItem("seatdesk_theme");
  const activeTheme = savedTheme === "light" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", activeTheme);

  const themeToggleButton = document.getElementById("theme-toggle-btn");
  const setThemeIcon = (theme) => {
    themeToggleButton.innerHTML = theme === "dark"
      ? '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><circle cx="12" cy="12" r="4"></circle><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"></path></svg>'
      : '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M20.2 15.2A8.5 8.5 0 0 1 8.8 3.8 8.5 8.5 0 1 0 20.2 15.2Z"></path></svg>';
    const nextModeLabel = theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
    themeToggleButton.setAttribute("aria-label", nextModeLabel);
    themeToggleButton.title = nextModeLabel;
  };
  setThemeIcon(activeTheme);
  themeToggleButton.addEventListener("click", () => {
    const nextTheme = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", nextTheme);
    localStorage.setItem("seatdesk_theme", nextTheme);
    setThemeIcon(nextTheme);
  });

  const searchForm = document.getElementById("search-form");
  const loginForm = document.getElementById("login-form");
  const tripList = document.getElementById("trip-list");
  const pagination = document.getElementById("pagination");
  const originInput = document.getElementById("origin");
  const suggestionList = document.getElementById("origin-suggestions");
  const seatGrid = document.getElementById("seat-grid");
  const seatModal = document.getElementById("seat-modal");
  const signoutModal = document.getElementById("signout-modal");
  const signoutButton = document.getElementById("signout-btn");
  tripList.addEventListener("mousemove", (event) => {
    const card = event.target instanceof Element ? event.target.closest(".trip-card") : null;
    if (!card) {
      return;
    }
    const rect = card.getBoundingClientRect();
    card.style.setProperty("--mouse-x", `${event.clientX - rect.left}px`);
    card.style.setProperty("--mouse-y", `${event.clientY - rect.top}px`);
  });
  document.getElementById("destination-cards").addEventListener("mousemove", (event) => {
    const tile = event.target instanceof Element ? event.target.closest(".dest-tile") : null;
    if (!tile) {
      return;
    }
    const rect = tile.getBoundingClientRect();
    tile.style.setProperty("--mouse-x", `${event.clientX - rect.left}px`);
    tile.style.setProperty("--mouse-y", `${event.clientY - rect.top}px`);
  });
  document.querySelectorAll(".dest-tile").forEach((tile) => {
    const image = tile.querySelector("img");
    if (image) {
      image.src = getCityImagePath(tile.getAttribute("data-city"), 0);
    }
  });
  const closeSignoutModal = () => {
    signoutModal.hidden = true;
    signoutButton.focus();
  };

  syncAuthUI();

  searchForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const origin = originInput.value.trim();
    const destination = document.getElementById("destination").value.trim();
    const maxFare = document.getElementById("max-fare").value.trim();

    if (maxFare !== "" && !/^[1-9]\d*$/.test(maxFare)) {
      setMessage("Max fare must be a positive whole number");
      return;
    }

    currentOrigin = origin;
    currentDestination = destination;
    currentMaxFare = maxFare;
    currentPage = 1;
    closeOriginSuggestions();
    loadTrips(true);
  });

  document.getElementById("swap-routes-btn").addEventListener("click", () => {
    const destinationInput = document.getElementById("destination");
    const previousOrigin = originInput.value;
    originInput.value = destinationInput.value;
    destinationInput.value = previousOrigin;
    closeOriginSuggestions();
  });

  originInput.addEventListener("input", () => {
    window.clearTimeout(suggestionTimer);
    const text = originInput.value.trim();
    suggestionRequest += 1;
    renderOriginSuggestions(text, localCityMatches(text));
    suggestionTimer = window.setTimeout(() => updateOriginSuggestions(text), 250);
  });

  originInput.addEventListener("focus", () => {
    if (originInput.value.trim()) {
      renderOriginSuggestions(originInput.value, localCityMatches(originInput.value));
    }
  });

  suggestionList.addEventListener("click", (event) => {
    const target = event.target instanceof Element ? event.target.closest("[data-city]") : null;
    if (!target) {
      return;
    }
    originInput.value = target.getAttribute("data-city");
    closeOriginSuggestions();
    originInput.focus();
  });

  document.addEventListener("click", (event) => {
    if (!(event.target instanceof Element) || !event.target.closest(".field-group")) {
      closeOriginSuggestions();
    }
  });

  document.querySelector(".quick-filters").addEventListener("click", (event) => {
    const chip = event.target instanceof Element ? event.target.closest(".filter-chip") : null;
    if (!chip) {
      return;
    }

    document.querySelectorAll(".filter-chip").forEach((item) => item.classList.remove("active"));
    chip.classList.add("active");
    if (chip.dataset.filter === "all") {
      originInput.value = "";
      document.getElementById("destination").value = "";
      document.getElementById("max-fare").value = "";
    } else if (chip.dataset.maxFare) {
      document.getElementById("max-fare").value = chip.dataset.maxFare;
    } else {
      originInput.value = chip.dataset.origin || "";
      document.getElementById("destination").value = chip.dataset.destination || "";
      document.getElementById("max-fare").value = "";
    }

    currentOrigin = originInput.value.trim();
    currentDestination = document.getElementById("destination").value.trim();
    currentMaxFare = document.getElementById("max-fare").value.trim();
    currentPage = 1;
    closeOriginSuggestions();
    loadTrips(true);
  });

  document.getElementById("destination-cards").addEventListener("click", (event) => {
    const tile = event.target instanceof Element ? event.target.closest(".dest-tile") : null;
    if (!tile) {
      return;
    }

    const city = tile.getAttribute("data-city");
    document.getElementById("destination").value = city;
    originInput.value = "";
    currentOrigin = "";
    currentDestination = city;
    currentPage = 1;
    closeOriginSuggestions();
    loadTrips(true);
  });

  pagination.addEventListener("click", (event) => {
    const button = event.target instanceof Element ? event.target.closest("[data-page]") : null;
    if (!button || button.disabled) {
      return;
    }
    const page = Number(button.getAttribute("data-page"));
    if (!Number.isInteger(page) || page < 1 || page > totalPages || page === currentPage) {
      return;
    }
    currentPage = page;
    loadTrips(true);
  });

  loginForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    loginUser(email, password)
      .then(({ ok, data }) => {
        if (ok && data.access_token) {
          localStorage.setItem("seatdesk_token", data.access_token);
          localStorage.setItem("seatdesk_email", email);
          syncAuthUI();
          setMessage(`Logged in as ${email}`);
        } else {
          setMessage(typeof data.detail === "string" ? data.detail : "Login failed");
        }
      })
      .catch(() => {
        setMessage("Could not reach SeatDesk");
      });
  });

  signoutButton.addEventListener("click", () => {
    signoutModal.hidden = false;
    document.getElementById("cancel-signout-btn").focus();
  });

  document.getElementById("cancel-signout-btn").addEventListener("click", closeSignoutModal);
  signoutModal.addEventListener("click", (event) => {
    if (event.target === signoutModal) {
      closeSignoutModal();
    }
  });
  document.getElementById("confirm-signout-btn").addEventListener("click", () => {
    localStorage.removeItem("seatdesk_token");
    localStorage.removeItem("seatdesk_email");
    signoutModal.hidden = true;
    if (!seatModal.hidden) {
      closeSeatModal();
    }
    syncAuthUI();
    setMessage("Signed out successfully");
  });

  tripList.addEventListener("click", (event) => {
    const button = event.target instanceof Element ? event.target.closest(".book-btn") : null;
    if (!button) {
      return;
    }

    const token = localStorage.getItem("seatdesk_token");
    if (!token) {
      setMessage("Please log in first");
      return;
    }

    const trip = tripsById.get(button.getAttribute("data-trip-id"));
    if (trip) {
      openSeatModal(trip);
    }
  });

  seatGrid.addEventListener("click", (event) => {
    const button = event.target instanceof Element ? event.target.closest(".seat-box.available, .seat-box.chosen") : null;
    if (!button || !currentTrip) {
      return;
    }

    const seat = button.getAttribute("data-seat");
    if (chosenSeats.includes(seat)) {
      chosenSeats = chosenSeats.filter((item) => item !== seat);
      button.classList.remove("chosen");
      button.classList.add("available");
    } else if (chosenSeats.length < 6) {
      chosenSeats.push(seat);
      button.classList.remove("available");
      button.classList.add("chosen");
    } else {
      setMessage("You can choose up to 6 seats");
      return;
    }
    updateSeatSummary();
  });

  document.getElementById("confirm-seat-btn").addEventListener("click", (event) => {
    if (!currentTrip || chosenSeats.length === 0) {
      return;
    }
    const token = localStorage.getItem("seatdesk_token");
    if (!token) {
      setMessage("Please log in first");
      return;
    }

    const confirmButton = event.currentTarget;
    confirmButton.disabled = true;
    createBooking(currentTrip.id, token, chosenSeats.length)
      .then(({ status, data }) => {
        if (status === 201) {
          setMessage(`Seat held: booking #${data.id}, INR ${data.amount_inr}`);
          showTicket(data);
          loadTrips(false);
        } else {
          setMessage(typeof data.detail === "string" ? data.detail : "Booking failed");
          updateSeatSummary();
        }
      })
      .catch(() => {
        setMessage("Could not reach SeatDesk");
        updateSeatSummary();
      });
  });

  document.getElementById("close-seat-modal").addEventListener("click", closeSeatModal);
  seatModal.addEventListener("click", (event) => {
    if (event.target instanceof Element && event.target.hasAttribute("data-close-modal")) {
      closeSeatModal();
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      if (!signoutModal.hidden) {
        closeSignoutModal();
      } else if (!seatModal.hidden) {
        closeSeatModal();
      }
    }
  });

  loadTrips(true);
});
