const API_BASE = "http://127.0.0.1:8000";

function fetchTrips(params) {
  const query = ["origin", "destination", "max_fare"]
    .filter((key) => params[key] !== "")
    .map((key) => `${key}=${encodeURIComponent(params[key])}`)
    .join("&");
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

function createBooking(tripId, token) {
  return fetch(`${API_BASE}/bookings`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ trip_id: Number(tripId), seats: 1 }),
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
