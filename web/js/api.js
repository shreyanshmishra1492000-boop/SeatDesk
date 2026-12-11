const API_BASE =
  window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1"
    ? "http://127.0.0.1:8000"
    : "https://seatdesk-backend.onrender.com";

function fetchTrips(params = {}) {
  const queryParams = new URLSearchParams();
  ["origin", "destination", "max_fare", "page", "limit"].forEach((key) => {
    const value = params[key];
    if (value !== undefined && value !== null && value !== "") {
      queryParams.set(key, String(value));
    }
  });
  const query = queryParams.toString();
  const url = `${API_BASE}/trips${query ? `?${query}` : ""}`;

  return fetch(url)
    .then((res) => res.json().then((data) => ({
      ok: res.ok,
      status: res.status,
      data,
    })))
    .catch((error) => {
      throw error;
    });
}

function fetchAiOriginSuggestions(text) {
  return fetch(`${API_BASE}/ai/search`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ query: text }),
  })
    .then((res) => res.json().then((data) => ({
      ok: res.ok,
      status: res.status,
      data,
    })))
    .catch((error) => {
      throw error;
    });
}

function loginUser(email, password) {
  return fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email, password }),
  })
    .then((res) => res.json().then((data) => ({
      ok: res.ok,
      status: res.status,
      data,
    })))
    .catch((error) => {
      throw error;
    });
}

function createBooking(tripId, token, seats = 1) {
  return fetch(`${API_BASE}/bookings`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ trip_id: Number(tripId), seats: Number(seats) }),
  })
    .then((res) => res.json().then((data) => ({
      ok: res.ok,
      status: res.status,
      data,
    })))
    .catch((error) => {
      throw error;
    });
}
