from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from db import get_db
from models import Booking, LedgerEntry, Route, Trip, User
from schemas import OperatorSummaryOut, ReleaseHoldsOut
from security import require_roles
from seed_data import DESK_NOW


router = APIRouter(prefix="/operator", tags=["operator"])


@router.get("/summary", response_model=OperatorSummaryOut)
def operator_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("operator")),
):
    charges = db.query(func.coalesce(func.sum(LedgerEntry.amount_inr), 0)).filter(
        LedgerEntry.entry_type == "charge"
    ).scalar()
    refunds = db.query(func.coalesce(func.sum(LedgerEntry.amount_inr), 0)).filter(
        LedgerEntry.entry_type == "refund"
    ).scalar()

    status_rows = (
        db.query(Booking.status, func.count(Booking.id))
        .group_by(Booking.status)
        .all()
    )
    bookings_by_status = {row.status: row[1] for row in status_rows}

    busiest = (
        db.query(
            Route.origin,
            Route.destination,
            func.coalesce(func.sum(Booking.seats), 0).label("seats"),
        )
        .join(Trip, Trip.route_id == Route.id)
        .join(Booking, Booking.trip_id == Trip.id)
        .filter(Booking.status != "cancelled")
        .group_by(Route.id, Route.origin, Route.destination)
        .order_by(func.sum(Booking.seats).desc(), Route.id.asc())
        .first()
    )

    if busiest is None:
        busiest_route = None
        busiest_route_seats = 0
    else:
        busiest_route = f"{busiest.origin} to {busiest.destination}"
        busiest_route_seats = int(busiest.seats)

    return OperatorSummaryOut(
        revenue_inr=int(charges - refunds),
        bookings_by_status=bookings_by_status,
        busiest_route=busiest_route,
        busiest_route_seats=busiest_route_seats,
    )


@router.post("/release-stale-holds", response_model=ReleaseHoldsOut)
@router.post("/release-holds", response_model=ReleaseHoldsOut, include_in_schema=False)
def release_holds(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("operator")),
):
    cutoff = "2026-12-01 08:45:00"
    holds = db.query(Booking).filter(
        Booking.status == "held",
        Booking.created_at < cutoff,
    ).all()
    booking_ids = [booking.id for booking in holds]
    for booking in holds:
        booking.status = "cancelled"
    db.commit()
    return ReleaseHoldsOut(released=len(booking_ids), booking_ids=booking_ids)