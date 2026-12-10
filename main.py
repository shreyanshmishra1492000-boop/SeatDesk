import os
import time

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlalchemy.orm import Session

from advisories import ADVISORIES
from algo import merge_sorted
from db import Base, engine, get_db
from llm_client import cosine_similarity, extract_trip_query
from mock_llm import mock_embed
from models import Booking, LedgerEntry, Route, Trip, User
from routes_auth import router as auth_router
from routes_bookings import router as bookings_router
from routes_operator import router as operator_router
from routes_trips import router as trips_router
from schemas import AISearchRequest, TimetableItemOut, TripOut
from security import compute_seats_left
from seed_data import DESK_NOW


Base.metadata.create_all(bind=engine)

app = FastAPI(title="SeatDesk")
allow_origins = ["http://localhost:5500"]
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "").strip()
if FRONTEND_ORIGIN:
    allow_origins.append(FRONTEND_ORIGIN)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_process_time_header(request, call_next):
    started_at = time.perf_counter()
    response = await call_next(request)
    response.headers["x-process-time"] = str(time.perf_counter() - started_at)
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


def trip_output(db: Session, trip: Trip) -> TripOut:
    route = db.get(Route, trip.route_id)
    return TripOut(
        id=trip.id,
        origin=route.origin,
        destination=route.destination,
        operator=trip.operator,
        departure_at=trip.departure_at,
        bus_type=trip.bus_type,
        fare_inr=trip.fare_inr,
        seats_left=compute_seats_left(db, trip),
    )


@app.get("/routes/{route_id}/timetable", response_model=list[TimetableItemOut])
def route_timetable(
    route_id: int,
    operator_a: str,
    operator_b: str,
    db: Session = Depends(get_db),
):
    route = db.get(Route, route_id)
    if route is None:
        raise HTTPException(status_code=404, detail="Route not found")

    trips = db.query(Trip).filter(
        Trip.route_id == route_id,
        Trip.departure_at >= DESK_NOW,
    ).all()
    list_a = sorted(
        [trip for trip in trips if trip.operator == operator_a],
        key=lambda trip: trip.departure_at,
    )
    list_b = sorted(
        [trip for trip in trips if trip.operator == operator_b],
        key=lambda trip: trip.departure_at,
    )
    merged = merge_sorted(list_a, list_b, key=lambda trip: trip.departure_at)
    return [
        {
            "trip_id": trip.id,
            "operator": trip.operator,
            "departure_at": trip.departure_at,
        }
        for trip in merged
    ]


@app.post("/ai/search")
def ai_search(body: AISearchRequest, db: Session = Depends(get_db)):
    try:
        parsed = extract_trip_query(body.query)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    query = db.query(Trip).join(Route, Trip.route_id == Route.id).filter(
        Trip.departure_at >= DESK_NOW
    )
    if parsed.origin is not None:
        query = query.filter(func.lower(Route.origin) == parsed.origin.lower())
    if parsed.destination is not None:
        query = query.filter(func.lower(Route.destination) == parsed.destination.lower())
    if parsed.bus_type is not None:
        query = query.filter(func.lower(Trip.bus_type) == parsed.bus_type.lower())
    if parsed.max_fare_inr is not None:
        query = query.filter(Trip.fare_inr <= parsed.max_fare_inr)

    total = query.count()
    trips = query.order_by(Trip.id.asc()).limit(5).all()
    return {
        "parsed": parsed,
        "total": total,
        "trips": [trip_output(db, trip) for trip in trips],
    }


@app.get("/advisories/search")
def search_advisories(
    q: str = Query(..., min_length=3),
    top_k: int = Query(default=3, ge=1, le=8),
):
    q_vec = mock_embed(q)
    matches = []
    for advisory in ADVISORIES:
        adv_vec = mock_embed(f"{advisory['title']} {advisory['text']}")
        raw_score = cosine_similarity(q_vec, adv_vec)
        matches.append({
            "id": advisory["id"],
            "title": advisory["title"],
            "score": round(raw_score, 4),
        })
    matches.sort(key=lambda item: (-item["score"], item["id"]))
    return matches[:top_k]


app.include_router(auth_router)
app.include_router(trips_router)
app.include_router(bookings_router)
app.include_router(operator_router)
app.mount("/", StaticFiles(directory="web", html=True), name="static")