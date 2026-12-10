from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from db import get_db
from models import Booking, LedgerEntry, Trip, User
from schemas import (
    BookingCancelOut,
    BookingCreate,
    BookingOut,
    BookingPageOut,
    BookingStatusUpdate,
)
from security import (
    compute_seats_left,
    hours_until,
    require_roles,
)
from seed_data import DESK_NOW


router = APIRouter(prefix="/bookings", tags=["bookings"])


def append_booking_notification(booking_id: int, seats: int, trip_id: int):
    with open("notifications.log", "a", encoding="utf-8") as log:
        log.write(
            f"booking {booking_id}: created {seats} seat(s) for trip {trip_id}\n"
        )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=BookingOut)
def create_booking(
    body: BookingCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("passenger")),
):
    trip = db.get(Trip, body.trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")
    if trip.departure_at < DESK_NOW:
        raise HTTPException(status_code=400, detail="Trip has already departed")

    seats_left = compute_seats_left(db, trip)
    if body.seats > seats_left:
        raise HTTPException(status_code=400, detail=f"Only {seats_left} seats left")

    booking = Booking(
        trip_id=trip.id,
        passenger_id=current_user.id,
        seats=body.seats,
        amount_inr=body.seats * trip.fare_inr,
        status="held",
        created_at=DESK_NOW,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    background_tasks.add_task(
        append_booking_notification,
        booking.id,
        booking.seats,
        booking.trip_id,
    )
    return booking


@router.get("", status_code=status.HTTP_200_OK, response_model=BookingPageOut)
def list_bookings(
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("passenger", "operator")),
):
    query = db.query(Booking)
    if status_filter is not None:
        query = query.filter(Booking.status == status_filter)
    if current_user.role == "passenger":
        query = query.filter(Booking.passenger_id == current_user.id)

    total = query.count()
    bookings = (
        query.order_by(Booking.id.asc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return BookingPageOut(
        items=bookings,
        total=total,
        page=page,
        limit=limit,
    )


@router.post("/{booking_id}/pay", status_code=status.HTTP_200_OK, response_model=BookingOut)
def pay_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("passenger")),
):
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.passenger_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not the booking owner")
    if booking.status != "held":
        raise HTTPException(status_code=400, detail="Only held bookings can be paid")

    booking.status = "confirmed"
    db.add(
        LedgerEntry(
            booking_id=booking.id,
            entry_type="charge",
            amount_inr=booking.amount_inr,
        )
    )
    db.commit()
    db.refresh(booking)
    return booking


@router.patch("/{booking_id}/status", status_code=status.HTTP_200_OK, response_model=BookingOut)
def update_booking_status(
    booking_id: int,
    body: BookingStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("operator", "conductor")),
):
    if body.status not in ("boarded", "completed"):
        raise HTTPException(
            status_code=422,
            detail="Status must be boarded or completed",
        )

    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")

    valid_transition = (
        booking.status == "confirmed" and body.status == "boarded"
    ) or (
        booking.status == "boarded" and body.status == "completed"
    )
    if not valid_transition:
        raise HTTPException(status_code=400, detail="Invalid status transition")

    booking.status = body.status
    db.commit()
    db.refresh(booking)
    return booking


@router.post("/{booking_id}/cancel", status_code=status.HTTP_200_OK, response_model=BookingCancelOut)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("passenger")),
):
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.passenger_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not the booking owner")
    if booking.status not in ("held", "confirmed"):
        raise HTTPException(status_code=400, detail="Booking cannot be cancelled")

    refund_inr = 0
    if booking.status == "held":
        booking.status = "cancelled"
    else:
        h = hours_until(booking.trip.departure_at, DESK_NOW)
        pct = 90 if h >= 24 else (50 if h >= 12 else 0)
        refund_inr = booking.amount_inr * pct // 100
        booking.status = "cancelled"
        if refund_inr > 0:
            db.add(
                LedgerEntry(
                    booking_id=booking.id,
                    entry_type="refund",
                    amount_inr=refund_inr,
                )
            )

    db.commit()
    return BookingCancelOut(
        id=booking.id,
        status="cancelled",
        refund_inr=refund_inr,
    )