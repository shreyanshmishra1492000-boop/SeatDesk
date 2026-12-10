from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from db import get_db
from models import Route, Trip
from schemas import TripOut, TripPageOut
from security import compute_seats_left
from seed_data import DESK_NOW


router = APIRouter(prefix="/trips", tags=["trips"])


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


@router.get("", status_code=status.HTTP_200_OK, response_model=TripPageOut)
def list_trips(
    origin: str | None = None,
    destination: str | None = None,
    bus_type: str | None = None,
    max_fare: int | None = Query(default=None, gt=0),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    query = db.query(Trip).join(Route, Trip.route_id == Route.id).filter(
        Trip.departure_at >= DESK_NOW
    )
    if origin is not None:
        query = query.filter(func.lower(Route.origin) == origin.lower())
    if destination is not None:
        query = query.filter(func.lower(Route.destination) == destination.lower())
    if bus_type is not None:
        query = query.filter(func.lower(Trip.bus_type) == bus_type.lower())
    if max_fare is not None:
        query = query.filter(Trip.fare_inr <= max_fare)

    total = query.count()
    trips = (
        query.order_by(Trip.id.asc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return TripPageOut(
        items=[trip_output(db, trip) for trip in trips],
        total=total,
        page=page,
        limit=limit,
    )


@router.get("/{trip_id}", status_code=status.HTTP_200_OK, response_model=TripOut)
def get_trip(trip_id: int, db: Session = Depends(get_db)):
    trip = db.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip_output(db, trip)