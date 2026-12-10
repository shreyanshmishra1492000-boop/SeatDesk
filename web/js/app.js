let currentOrigin = "";
let currentDestination = "";
let currentMaxFare = "";

function setMessage(text) {
  document.getElementById("message").textContent = text;
}

function renderTrips(items) {
  const tripList = document.getElementById("trip-list");
  tripList.replaceChildren();

  if (!items || items.length === 0) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "No trips found";
    tripList.appendChild(empty);
    return;
  }

  items.forEach((trip) => {
    const card = document.createElement("article");
    card.className = "trip-card";

    const heading = document.createElement("h3");
    heading.textContent = `${trip.origin} to ${trip.destination}`;

    const operator = document.createElement("p");
    operator.textContent = `${trip.operator} - ${trip.bus_type}`;

    const departure = document.createElement("p");
    departure.textContent = trip.departure_at;

    const fare = document.createElement("p");
    fare.textContent = `INR ${trip.fare_inr}`;

    const seats = document.createElement("p");
    seats.textContent = `${trip.seats_left} seats left`;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "book-btn";
    btn.textContent = "Book seat";
    btn.setAttribute("data-trip-id", String(trip.id));

    card.appendChild(heading);
    card.appendChild(operator);
    card.appendChild(departure);
    card.appendChild(fare);
    card.appendChild(seats);
    card.appendChild(btn);
    tripList.appendChild(card);
  });
}

function loadTrips(updateMessage = true) {
  return fetchTrips({
    origin: currentOrigin,
    destination: currentDestination,
    max_fare: currentMaxFare,
  })
    .then(({ ok, data }) => {
      if (ok) {
        renderTrips(data.items);
        if (updateMessage) {
          setMessage(`${data.total} trips found`);
        }
      } else {
        setMessage(typeof data.detail === "string" ? data.detail : "Request failed");
      }
    })
    .catch(() => {
      setMessage("Could not reach SeatDesk");
    });
}

document.addEventListener("DOMContentLoaded", () => {
  const searchForm = document.getElementById("search-form");
  const loginForm = document.getElementById("login-form");
  const tripList = document.getElementById("trip-list");

  searchForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const origin = document.getElementById("origin").value.trim();
    const destination = document.getElementById("destination").value.trim();
    const maxFare = document.getElementById("max-fare").value.trim();

    if (maxFare !== "" && !/^[1-9]\d*$/.test(maxFare)) {
      setMessage("Max fare must be a positive whole number");
      return;
    }

    currentOrigin = origin;
    currentDestination = destination;
    currentMaxFare = maxFare;
    loadTrips(true);
  });

  loginForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    loginUser(email, password)
      .then(({ ok, data }) => {
        if (ok && data.access_token) {
          localStorage.setItem("seatdesk_token", data.access_token);
          setMessage(`Logged in as ${email}`);
        } else {
          setMessage(typeof data.detail === "string" ? data.detail : "Login failed");
        }
      })
      .catch(() => {
        setMessage("Could not reach SeatDesk");
      });
  });

  tripList.addEventListener("click", (event) => {
    const btn = event.target.closest(".book-btn");
    if (!btn) {
      return;
    }

    const tripId = btn.getAttribute("data-trip-id");
    const token = localStorage.getItem("seatdesk_token");
    if (!token) {
      setMessage("Please log in first");
      return;
    }

    createBooking(tripId, token)
      .then(({ status, data }) => {
        if (status === 201) {
          setMessage(`Seat held: booking #${data.id}, INR ${data.amount_inr}`);
          loadTrips(false);
        } else {
          setMessage(typeof data.detail === "string" ? data.detail : "Booking failed");
        }
      })
      .catch(() => {
        setMessage("Could not reach SeatDesk");
      });
  });

  loadTrips(true);
});
