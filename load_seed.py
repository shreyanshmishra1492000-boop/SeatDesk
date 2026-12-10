import bcrypt

from db import Base, SessionLocal, engine
from models import Booking, LedgerEntry, Route, Trip, User
from seed_data import DEMO_PASSWORD, build


def load():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    data = build()
    password_hash = bcrypt.hashpw(
        DEMO_PASSWORD.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")

    session = SessionLocal()
    try:
        users = [
            User(
                id=row["id"],
                email=row["email"],
                password_hash=password_hash,
                full_name=row["full_name"],
                role=row["role"],
            )
            for row in data["users"]
        ]
        session.add_all(users)
        session.flush()

        routes = [
            Route(
                id=row["id"],
                origin=row["origin"],
                destination=row["destination"],
                distance_km=row["distance_km"],
            )
            for row in data["routes"]
        ]
        session.add_all(routes)
        session.flush()

        trips = [
            Trip(
                id=row["id"],
                route_id=row["route_id"],
                operator=row["operator"],
                departure_at=row["departure_at"],
                bus_type=row["bus_type"],
                fare_inr=row["fare_inr"],
                total_seats=row["total_seats"],
            )
            for row in data["trips"]
        ]
        session.add_all(trips)
        session.flush()

        bookings = [
            Booking(
                id=row["id"],
                trip_id=row["trip_id"],
                passenger_id=row["passenger_id"],
                seats=row["seats"],
                amount_inr=row["amount_inr"],
                status=row["status"],
                created_at=row["created_at"],
            )
            for row in data["bookings"]
        ]
        session.add_all(bookings)
        session.flush()

        ledger_entries = [
            LedgerEntry(
                id=index,
                booking_id=row["booking_id"],
                entry_type=row["entry_type"],
                amount_inr=row["amount_inr"],
            )
            for index, row in enumerate(data["ledger"], start=1)
        ]
        session.add_all(ledger_entries)
        session.commit()

        print(
            f"loaded: users={len(users)} routes={len(routes)} "
            f"trips={len(trips)} bookings={len(bookings)} "
            f"ledger={len(ledger_entries)}"
        )
    finally:
        session.close()


if __name__ == "__main__":
    load()