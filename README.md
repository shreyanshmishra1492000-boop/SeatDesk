## Live Demo
Resource	Link
Live Web Client	https://seat-desk-pi.vercel.app
Live Backend API	https://seatdesk-backend.onrender.com
Interactive Swagger Docs	https://seatdesk-backend.onrender.com/docs
Evaluation Repository (main)	https://github.com/shreyanshmishra1492000-boop/SeatDesk/tree/main
Demo Accounts
All seeded accounts use the deterministic password defined in seed_data.py:

## DEMO_PASSWORD = SeatDesk@2026
Role	Email
Passenger	diya@mail.test
Passenger	aarav@mail.test
Conductor	conductor.one@seatdesk.test
Operator	ops.manager@seatdesk.test

## Run

From a clean clone:

1. Create a virtual environment:
   ```powershell
   python -m venv .venv
   ```

2. Activate it on Windows PowerShell:
   ```powershell
   .venv\Scripts\Activate.ps1
   ```
   Activate it on macOS/Linux:
   ```bash
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```text
   pip install -r requirements.txt
   ```

4. Copy the environment template:

   Windows:
   ```powershell
   copy .env.example .env
   ```

   macOS/Linux:
   ```bash
   cp .env.example .env
   ```

5. Seed the database:
   ```text
   python load_seed.py
   ```

6. Start the API server:
   ```text
   uvicorn main:app --port 8000
   ```

7. Start the static browser client from the `web/` directory:
   ```bash
   cd web
   python -m http.server 5500
   ```
   Open `http://localhost:5500` in a browser.

API verification base:
```text
http://127.0.0.1:8000
```

## Configuration

- `DATABASE_URL`: SQLAlchemy database connection string. The default is `sqlite:///./seatdesk.db`, which stores the application database locally in SQLite.
- `JWT_SECRET`: Secret key used to sign and verify JSON Web Tokens.
- `JWT_EXPIRE_MINUTES`: Lifetime of an issued access token, in minutes.
- `LLM_MODE`: Selects the language-model integration mode. The default `LLM_MODE=mock` uses deterministic local/mock behavior.
- `GEMINI_API_KEY`: API credential used when an external Gemini integration is configured; it may remain blank while using mock mode.

To use a hosted PostgreSQL database, set `DATABASE_URL` to the PostgreSQL connection string for the hosted provider, such as Supabase. When seed scripts insert explicit IDs, PostgreSQL sequences must be synchronized to `MAX(id)` for the relevant tables so subsequent auto-increment inserts do not collide.

## Endpoint table

| Method | Path | Allowed Roles | Success Status | Failure Statuses |
|---|---|---|---|---|
| GET | `/health` | Public | 200 | - |
| POST | `/auth/register` | Public | 201 | 400, 422 |
| POST | `/auth/login` | Public | 200 | 401, 422 |
| GET | `/auth/me` | Any authenticated user | 200 | 401 |
| GET | `/trips` | Public | 200 | 422 |
| GET | `/trips/{trip_id}` | Public | 200 | 404 |
| POST | `/bookings` | passenger | 201 | 400, 401, 403, 404, 422 |
| GET | `/bookings` | passenger, operator | 200 | 401, 403, 422 |
| POST | `/bookings/{booking_id}/pay` | passenger owner | 200 | 400, 401, 403, 404 |
| PATCH | `/bookings/{booking_id}/status` | operator, conductor | 200 | 400, 401, 403, 404, 422 |
| POST | `/bookings/{booking_id}/cancel` | passenger owner | 200 | 400, 401, 403, 404 |
| GET | `/operator/summary` | operator | 200 | 401, 403 |
| POST | `/operator/release-stale-holds` | operator | 200 | 401, 403 |
| GET | `/routes/{route_id}/timetable` | Public | 200 | 404, 422 |
| POST | `/ai/search` | Public | 200 | 422, 502 |
| GET | `/advisories/search` | Public | 200 | 422 |

## Algorithms

| Function | Behavior | Time Complexity |
|---|---|---|
| `merge_sorted` | Merge two sorted sequences in sorted order. | `O(n + m)` |
| `second_highest_fare` | Return the second-highest distinct fare, or `None` when there is no second-highest distinct fare. | `O(n)` |
| `duplicate_bookings` | Identify passenger-trip pairs that occur more than once and return them in sorted order. | `O(n)` |
| `pairs_for_budget_nested` | Use nested iteration to find index pairs whose fares sum to the budget. | `O(n^2)` |
| `pairs_for_budget_hashed` | Use previously seen fares to find index pairs whose fares sum to the budget. | `O(n)` |

On the 50-trip dataset, `pairs_for_budget_nested` performs `1225` comparisons (`50 * 49 / 2`) for both budgets, while `pairs_for_budget_hashed` performs `50` dictionary lookups.

A dictionary lookup does not grow with the list's length because a hash table computes a hash index directly from the key's value, giving `O(1)` average lookup time independent of how many items are already stored.

## Verification log

**Database Reports (`R1-R5`)**

- R1: `10` routes were returned. Each route row reports its booking count and the totals for non-cancelled seats and non-cancelled amounts.
- R2: `AC Seater: 67750`, `AC Sleeper: 70930`.
- R3: zero-booking trips are `trips 13, 17, 20, 50`. R3 returns all 4, including 13, 17, and 20; `seed_data.py` only explicitly bypasses trip 50 while random sampling leaves 3 other trips unselected.
- R4: `12` stale held bookings are before `2026-12-01 08:45:00`.
- R5: `charge: 90 entries, 195670 INR`; `refund: 12 entries, 12965 INR`.

**API Walkthrough (`W01-W28`) & CORS/JWT Checks**

- W01: `GET /health` -> `200`, `{"status":"ok"}`.
- W02: login with wrong credentials -> `401`, `Wrong email or password`.
- W03: `GET /auth/me` with the Aarav token -> `200`, passenger id `5`, email `aarav@mail.test`, full name `Aarav Rao`, no password hash.
- W04: `GET /auth/me` without a token -> `401`.
- W05: register a new user -> `201`, access token returned.
- W06: duplicate registration -> `400`.
- W07: short registration credential -> `422`.
- W08: `GET /trips` -> `200`, `40` trips, first-page ids `[2,3,4,5,7,8,9,10,12,13]`, and process-time header present.
- W09: Pune to Goa -> `200`, `4` trips, ids `[42,43,44,45]`.
- W10: fare at or below `600` -> `200`, `12` trips, first-page ids `[5,8,9,10,22,23,24,25,27,28]`.
- W11: Pune to Goa at or below `800` -> `200`, `2` trips, ids `[42,43]`.
- W12: page `2`, limit `15` -> `200`, ids `[20,22,23,24,25,27,28,29,30,32,33,34,35,37,38]`.
- W13: fare `0` and limit `51` -> both `422`.
- W14: trip `22` -> `200` with Pune to Mumbai, departure `2026-12-01 18:00:00`, `AC Seater`, fare `280`, seats `35`; trip `999` -> `404`.
- W15: passenger access to operator summary -> `403`.
- W16: operator summary -> `200`, revenue `182705`, statuses confirmed `62`, cancelled `18`, held `14`, completed `16`, busiest route Goa to Mumbai with `38` seats.
- W17: stale hold release -> `200`, `12` released with ids `[8,11,14,25,28,58,63,78,104,105,106,107]`; repeat -> `0`.
- W18: summary after stale hold release -> revenue `182705`, statuses confirmed `62`, cancelled `30`, held `2`, completed `16`, busiest route Goa to Mumbai with `34` seats.
- W19: passenger books `3` seats on trip `22` -> `201`, booking `111`, amount `840`, status held, seats left `32`, notification logged.
- W20: seats `0`, seats `7`, unknown trip, departed trip, operator role, and missing token checks -> `422`, `422`, `404`, `400`, `403`, `401` respectively.
- W21: four `6`-seat bookings on trip `15` -> ids `112` through `115`, each amount `8940`, seats left `0`; additional booking -> `400`.
- W22: non-owner payment -> `403`; owner payment -> confirmed `200`; repeat payment -> `400`.
- W23: summary after payment -> revenue `183545`, statuses confirmed `63`, cancelled `30`, held `6`, completed `16`, busiest route Bengaluru to Hyderabad with `47` seats.
- W24: passenger status change -> `403`; invalid completed-first -> `400`; held status -> `422`; boarded -> `200`; repeat boarded -> `400`; completed -> `200`; completed booking cancellation -> `400`.
- W25: cancellation checks for bookings `3`, `18`, `1`, and `6` return refunds `740`, `2034`, `0`, and `0`; repeat cancellation -> `400`; not-owner cancellation -> `403`.
- W26: held bookings for operator -> `200`, total `5`, ids `[38,112,113,114,115]`.
- W27: Aarav booking page -> `200`, total `15`, ids `[22,27,28,35,41,62,72,82,91,106]`; conductor is forbidden `403`; operator page -> `200`, total `115`.
- W28: final summary -> revenue `180771`, statuses confirmed `59`, cancelled `34`, held `5`, completed `17`, busiest route Bengaluru to Hyderabad with `45` seats.
- JWT: altered signature and altered payload both return `401`.
- CORS preflight: `http://localhost:5500` is allowed and receives `access-control-allow-origin: http://localhost:5500`; a disallowed origin is rejected with `400` and has no allow-origin header.
- Final ledger: `105` rows and `14` refunds.

**Algorithms & Assistant Checkpoints (`C1-C4`)**

- C1: merge, second-highest, duplicate, and pair-search unit checks pass. Seed data second-highest fare is `1500`; duplicate bookings are `(6,15)`, `(15,48)`, `(18,47)`, and `(20,43)`. Budget `1000` pairs are `[(0,25),(2,24),(23,42),(27,42)]`; budget `1500` pairs are `[(0,34),(2,33),(17,29),(20,30),(20,43),(25,40),(35,45),(35,47),(42,44),(45,46),(46,47)]`. Nested and hashed pair counts are `1225` and `50`.
- C2: timetable route `1` returns `[2,3,4,5]`; swapped operator order also returns `[2,3,4,5]`; one missing operator returns `[2,4]`; unknown route returns `404`, and a missing required operator returns `422`.
- C3: Pune to Goa under `800` -> `[42,43]`; Mumbai to Goa sleeper below `1200` -> `[]`; non-AC Hyderabad to Pune -> `[47,48]`; Chennai -> `[7,8,9,10]`; cheap bus to Bengaluru within `600` -> `[8,9,10]`. Unparseable or unserved queries return `502`.
- C4: cosine similarity checks pass for identical, orthogonal, equal-direction, opposite, and zero vectors. Ranked advisory results pass for refund/cancellation, luggage, seat hold, and child fare queries. The verified ranked IDs and scores are:
  - refund for cancelling a ticket: `(1,0.4042)`, `(3,0.3397)`, `(8,0.2981)`
  - luggage kg allowance: `(2,0.6236)`, `(6,0.2722)`, `(3,0.2265)`
  - pay seat hold within minutes: `(5,0.6025)`, `(7,0.2683)`, `(3,0.2631)`
  - child ticket: `(7,0.4243)`, `(3,0.2774)`, `(8,0.1826)`
- C4 invalid short advisory query -> `422`.

**Browser Client Checkpoints (`F1-F10`)**

- F1-F10 verified at `http://localhost:5500`: F1 initial load -> `40 trips found`; F2 Pune to Goa -> `4` cards; F3 invalid fare -> fare validation message; F4 fare filter -> `12 trips found`; F5 Delhi empty state -> no trips found; F6 signed out booking -> `Please log in first`; F7 wrong credentials -> `Wrong email or password`; F8 successful login -> `Logged in as diya@mail.test`; F9 successful hold -> `Seat held: booking #111, INR 620`; F10 trip-22 seats left drop from `41` to `40`.
