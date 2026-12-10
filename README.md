# SeatDesk — Intercity Bus Seat-Booking & Operations Platform

SeatDesk is a full-stack intercity bus booking and operations platform for passengers, conductors, and operators. It combines real-time seat inventory, short-lived unpaid holds, role-based workflows, audit-ready ledger entries, and conversational trip/advisory search in a lightweight FastAPI and vanilla-JavaScript application.

## Live Demo

| Resource | Link |
|---|---|
| Live Web Client | https://seat-desk-pi.vercel.app |
| Live Backend API | https://seatdesk-backend.onrender.com |
| Interactive Swagger Docs | https://seatdesk-backend.onrender.com/docs |
| Evaluation Repository (`main`) | https://github.com/shreyanshmishra1492000-boop/SeatDesk/tree/main |

## Demo Accounts

All seeded accounts use the deterministic password defined in `seed_data.py`:

```text
DEMO_PASSWORD = SeatDesk@2026
```

| Role | Email |
|---|---|
| Passenger | `diya@mail.test` |
| Passenger | `aarav@mail.test` |
| Conductor | `conductor.one@seatdesk.test` |
| Operator | `ops.manager@seatdesk.test` |

## Key Features

- **Real-time seat inventory:** Seat availability is calculated against active, confirmed, and completed bookings.
- **15-minute unpaid holds:** Held seats are released automatically after 15 minutes by the stale-hold workflow.
- **Time-tiered cancellation refunds:** Refund 90% at least 24 hours before departure, 50% between 12 and 24 hours, and 0% within 12 hours.
- **Audit ledger:** Charges and refunds are recorded as ledger entries for transparent financial history.
- **JWT + bcrypt access control:** Secure password hashing and signed bearer tokens protect passenger, conductor, and operator actions.
- **Role-based operations:** Passengers manage bookings, conductors update boarding status, and operators monitor revenue and operations.
- **Efficient algorithms:** Sorted timetable merging uses `O(n + m)`, while linear second-highest-fare and duplicate/pair analyses use `O(n)`.
- **Natural-language trip search:** `POST /ai/search` extracts route, bus, and fare constraints from user queries.
- **Semantic advisory search:** `GET /advisories/search` ranks travel policies and guidance by cosine similarity.
- **Safe browser client:** A vanilla JavaScript interface renders server data safely and avoids unsafe HTML interpolation.

## Architecture

```text
Vanilla JS Web Client
        |
        | REST / JSON + bearer JWT
        v
FastAPI Backend
  - Authentication and role authorization
  - Trip and booking workflows
  - Seat inventory and hold expiration
  - Cancellation and refund policy
  - Ledger and operator reporting
  - AI/advisory search endpoints
        |
        v
SQLAlchemy 2.0
        |
        v
SQLite locally / PostgreSQL when configured
```

## Tech Stack

| Area | Technologies |
|---|---|
| Backend | FastAPI, SQLAlchemy 2.0, Pydantic v2, PyJWT, bcrypt |
| Database | SQLite, with a PostgreSQL-portable SQLAlchemy schema |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Deployment | Render Web Service for the API; Render Static Site for the web client |

## Local Setup

### Prerequisites

- Python 3.10+
- `pip`

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure the environment

Copy the example environment file if present:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Key settings:

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy database connection | `sqlite:///./seatdesk.db` |
| `JWT_SECRET` | Signs and verifies access tokens | Development default |
| `JWT_EXPIRE_MINUTES` | Access-token lifetime | `1440` |
| `LLM_MODE` | Trip-search integration mode | `mock` |
| `GEMINI_API_KEY` | External Gemini credential | Optional |
| `FRONTEND_ORIGIN` | Additional deployed frontend CORS origin | Optional |

The mock LLM mode works locally without an external API key.

### 4. Seed the database

```bash
python load_seed.py
```

### 5. Start the API

```bash
uvicorn main:app --reload --port 8000
```

The API is available at `http://127.0.0.1:8000`, with Swagger UI at `http://127.0.0.1:8000/docs`.

### 6. Start the web client

From the `web/` directory:

```bash
cd web
python -m http.server 5500
```

Open `http://localhost:5500`.

## API Endpoints

| Method | Path | Description | Allowed Roles / Status |
|---|---|---|---|
| `GET` | `/health` | API health check | Public — `200` |
| `POST` | `/auth/register` | Register a passenger account | Public — `201` |
| `POST` | `/auth/login` | Login and receive a JWT | Public — `200` |
| `GET` | `/auth/me` | Get the authenticated user's profile | Authenticated — `200` |
| `GET` | `/trips` | List and filter paginated trips | Public — `200` |
| `GET` | `/trips/{trip_id}` | Get trip details | Public — `200` |
| `POST` | `/bookings` | Hold seats for a trip | Passenger — `201` |
| `GET` | `/bookings` | List or page through bookings | Passenger / Operator — `200` |
| `POST` | `/bookings/{booking_id}/pay` | Confirm payment for a held booking | Passenger owner — `200` |
| `PATCH` | `/bookings/{booking_id}/status` | Update the passenger journey status | Operator / Conductor — `200` |
| `POST` | `/bookings/{booking_id}/cancel` | Cancel and calculate an applicable refund | Passenger owner — `200` |
| `GET` | `/operator/summary` | Get operations and revenue metrics | Operator — `200` |
| `POST` | `/operator/release-stale-holds` | Release unpaid holds older than 15 minutes | Operator — `200` |
| `GET` | `/routes/{route_id}/timetable` | Merge two operator timetables | Public — `200` |
| `POST` | `/ai/search` | Search trips using natural language | Public — `200` |
| `GET` | `/advisories/search` | Rank travel advisories semantically | Public — `200` |

### Example API Calls

```bash
curl http://127.0.0.1:8000/health
curl "http://127.0.0.1:8000/trips?origin=Pune&destination=Goa&max_fare=800"
curl "http://127.0.0.1:8000/advisories/search?q=refund&top_k=3"
```

## PostgreSQL Deployment Notes

Set `DATABASE_URL` to a PostgreSQL connection string. If PostgreSQL sequences are used after importing explicit seed IDs, synchronize them against the maximum ID in each table before accepting new records.

## Repository Structure

```text
main.py             FastAPI app, CORS, static client mounting, health and search routes
routes_auth.py      Registration, login, and authenticated profile
routes_trips.py     Trip listing and detail endpoints
routes_bookings.py  Booking holds, payment, status, and cancellation workflows
routes_operator.py  Operator summary and stale-hold release
algo.py             Search and timetable algorithm implementations
advisories.py       Advisory corpus
llm_client.py       Trip-query and embedding integrations
mock_llm.py         Deterministic mock search behavior
seed_data.py        Deterministic seed users, trips, bookings, and ledger data
web/                Browser client (HTML, CSS, and JavaScript)
sql/                SQL reports
```
