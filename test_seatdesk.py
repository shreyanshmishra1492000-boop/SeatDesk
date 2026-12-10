import base64
import json
import math
import os

from fastapi.testclient import TestClient

from load_seed import load


if os.path.exists("notifications.log"):
    os.remove("notifications.log")
load()

from main import app
from seed_data import DEMO_PASSWORD


client = TestClient(app)


def login(email):
    response = client.post(
        "/auth/login",
        json={"email": email, "password": DEMO_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def checkpoint(step, request, response, expected_status, values=None):
    assert response.status_code == expected_status, (
        f"{step} {request}: expected {expected_status}, "
        f"got {response.status_code}: {response.text}"
    )
    detail = f" | {values}" if values is not None else ""
    print(f"{step} {request} -> {response.status_code}{detail}")


def ids(page):
    return [item["id"] for item in page["items"]]


aarav = login("aarav@mail.test")
ops = login("ops.manager@seatdesk.test")
diya = login("diya@mail.test")
conductor = login("conductor.one@seatdesk.test")

# W01
r = client.get("/health")
checkpoint("W01", "GET /health", r, 200, r.json())
assert r.json() == {"status": "ok"}

# W02
r = client.post(
    "/auth/login",
    json={"email": "aarav@mail.test", "password": "wrong-password"},
)
checkpoint("W02", "POST /auth/login (wrong password)", r, 401, r.json())
assert r.json()["detail"] == "Wrong email or password"

# W03
r = client.get("/auth/me", headers=aarav)
checkpoint("W03", "GET /auth/me (aarav)", r, 200, r.json())
assert r.json()["id"] == 5
assert r.json()["email"] == "aarav@mail.test"
assert r.json()["full_name"] == "Aarav Rao"
assert r.json()["role"] == "passenger"
assert "password_hash" not in r.json()

# W04
r = client.get("/auth/me")
checkpoint("W04", "GET /auth/me (no token)", r, 401)

# W05
registration = {
    "email": "new.user@mail.test",
    "password": "Password1",
    "full_name": "New User",
}
r = client.post("/auth/register", json=registration)
checkpoint("W05", "POST /auth/register", r, 201, list(r.json()))
assert "access_token" in r.json()
assert r.json()["token_type"] == "bearer"

# W06
r = client.post("/auth/register", json=registration)
checkpoint("W06", "POST /auth/register (duplicate)", r, 400, r.json())

# W07
r = client.post(
    "/auth/register",
    json={
        "email": "short.password@mail.test",
        "password": "short",
        "full_name": "Short Password",
    },
)
checkpoint("W07", "POST /auth/register (short password)", r, 422)

# W08
r = client.get("/trips")
page = r.json()
checkpoint("W08", "GET /trips", r, 200, {"total": page["total"], "ids": ids(page)})
assert page["total"] == 40
assert page["page"] == 1
assert page["limit"] == 10
assert ids(page) == [2, 3, 4, 5, 7, 8, 9, 10, 12, 13]
assert "x-process-time" in r.headers
assert page["items"][0] == {
    "id": 2,
    "origin": "Bengaluru",
    "destination": "Chennai",
    "operator": "Highway Kings",
    "departure_at": "2026-12-01 18:00:00",
    "bus_type": "AC Sleeper",
    "fare_inr": 920,
    "seats_left": 26,
}

# W09
r = client.get("/trips?origin=Pune&destination=Goa")
page = r.json()
checkpoint("W09", "GET /trips?origin=Pune&destination=Goa", r, 200, ids(page))
assert page["total"] == 4
assert ids(page) == [42, 43, 44, 45]

# W10
r = client.get("/trips?max_fare=600")
page = r.json()
checkpoint("W10", "GET /trips?max_fare=600", r, 200, ids(page))
assert page["total"] == 12
assert ids(page) == [5, 8, 9, 10, 22, 23, 24, 25, 27, 28]

# W11
r = client.get("/trips?origin=pune&destination=goa&max_fare=800")
page = r.json()
checkpoint("W11", "GET /trips?origin=pune&destination=goa&max_fare=800", r, 200, ids(page))
assert page["total"] == 2
assert ids(page) == [42, 43]

# W12
r = client.get("/trips?page=2&limit=15")
page = r.json()
checkpoint("W12", "GET /trips?page=2&limit=15", r, 200, ids(page))
assert page["total"] == 40
assert page["page"] == 2
assert page["limit"] == 15
assert ids(page) == [20, 22, 23, 24, 25, 27, 28, 29, 30, 32, 33, 34, 35, 37, 38]

# W13
r = client.get("/trips?max_fare=0")
checkpoint("W13", "GET /trips?max_fare=0", r, 422)
r = client.get("/trips?limit=51")
checkpoint("W13", "GET /trips?limit=51", r, 422)

# W14
r = client.get("/trips/22")
trip = r.json()
checkpoint("W14", "GET /trips/22", r, 200, trip)
assert (
    trip["origin"],
    trip["destination"],
    trip["departure_at"],
    trip["bus_type"],
    trip["fare_inr"],
    trip["seats_left"],
) == ("Pune", "Mumbai", "2026-12-01 18:00:00", "AC Seater", 280, 35)
r = client.get("/trips/999")
checkpoint("W14", "GET /trips/999", r, 404)

# W15
r = client.get("/operator/summary", headers=aarav)
checkpoint("W15", "GET /operator/summary (aarav)", r, 403)

# W16
r = client.get("/operator/summary", headers=ops)
summary = r.json()
checkpoint("W16", "GET /operator/summary (ops)", r, 200, summary)
assert summary["revenue_inr"] == 182705
assert summary["bookings_by_status"] == {
    "confirmed": 62,
    "cancelled": 18,
    "held": 14,
    "completed": 16,
}
assert summary["busiest_route"] == "Goa to Mumbai"
assert summary["busiest_route_seats"] == 38

# W17
r = client.post("/operator/release-stale-holds", headers=ops)
released = r.json()
checkpoint("W17", "POST /operator/release-stale-holds", r, 200, released)
assert released["released"] == 12
assert released["booking_ids"] == [8, 11, 14, 25, 28, 58, 63, 78, 104, 105, 106, 107]
r = client.post("/operator/release-stale-holds", headers=ops)
checkpoint("W17", "POST /operator/release-stale-holds (repeat)", r, 200, r.json())
assert r.json()["released"] == 0

# W18
r = client.get("/operator/summary", headers=ops)
summary = r.json()
checkpoint("W18", "GET /operator/summary (ops)", r, 200, summary)
assert summary["revenue_inr"] == 182705
assert summary["bookings_by_status"] == {
    "confirmed": 62,
    "cancelled": 30,
    "held": 2,
    "completed": 16,
}
assert summary["busiest_route"] == "Goa to Mumbai"
assert summary["busiest_route_seats"] == 34

# W19
r = client.post("/bookings", json={"trip_id": 22, "seats": 3}, headers=aarav)
booking = r.json()
checkpoint("W19", "POST /bookings (trip 22, 3 seats)", r, 201, booking)
assert booking == {
    "id": 111,
    "trip_id": 22,
    "passenger_id": 5,
    "seats": 3,
    "amount_inr": 840,
    "status": "held",
    "created_at": "2026-12-01 09:00:00",
}
with open("notifications.log", encoding="utf-8") as log:
    assert any(line.startswith("booking 111:") for line in log)
r = client.get("/trips/22")
checkpoint("W19", "GET /trips/22 after booking", r, 200, {"seats_left": r.json()["seats_left"]})
assert r.json()["seats_left"] == 32

# W20
r = client.post("/bookings", json={"trip_id": 22, "seats": 0}, headers=aarav)
checkpoint("W20", "POST /bookings (seats 0)", r, 422)
r = client.post("/bookings", json={"trip_id": 22, "seats": 7}, headers=aarav)
checkpoint("W20", "POST /bookings (seats 7)", r, 422)
r = client.post("/bookings", json={"trip_id": 999, "seats": 1}, headers=aarav)
checkpoint("W20", "POST /bookings (unknown trip)", r, 404)
r = client.post("/bookings", json={"trip_id": 1, "seats": 1}, headers=aarav)
checkpoint("W20", "POST /bookings (departed trip)", r, 400)
r = client.post("/bookings", json={"trip_id": 22, "seats": 1}, headers=ops)
checkpoint("W20", "POST /bookings (operator)", r, 403)
r = client.post("/bookings", json={"trip_id": 22, "seats": 1})
checkpoint("W20", "POST /bookings (no token)", r, 401)

# W21
for expected_id in range(112, 116):
    r = client.post("/bookings", json={"trip_id": 15, "seats": 6}, headers=aarav)
    booking = r.json()
    checkpoint(f"W21.{expected_id - 111}", "POST /bookings (trip 15, 6 seats)", r, 201, booking)
    assert booking["id"] == expected_id
    assert booking["amount_inr"] == 8940
r = client.get("/trips/15")
checkpoint("W21", "GET /trips/15", r, 200, {"seats_left": r.json()["seats_left"]})
assert r.json()["seats_left"] == 0
r = client.post("/bookings", json={"trip_id": 15, "seats": 1}, headers=aarav)
checkpoint("W21", "POST /bookings (trip 15 full)", r, 400, r.json())
assert "0" in r.json()["detail"]

# W22
r = client.post("/bookings/111/pay", headers=diya)
checkpoint("W22", "POST /bookings/111/pay (diya)", r, 403)
r = client.post("/bookings/111/pay", headers=aarav)
checkpoint("W22", "POST /bookings/111/pay (aarav)", r, 200, {"status": r.json()["status"]})
assert r.json()["status"] == "confirmed"
r = client.post("/bookings/111/pay", headers=aarav)
checkpoint("W22", "POST /bookings/111/pay (repeat)", r, 400)

# W23
r = client.get("/operator/summary", headers=ops)
summary = r.json()
checkpoint("W23", "GET /operator/summary (ops)", r, 200, summary)
assert summary["revenue_inr"] == 183545
assert summary["bookings_by_status"] == {
    "confirmed": 63,
    "cancelled": 30,
    "held": 6,
    "completed": 16,
}
assert summary["busiest_route"] == "Bengaluru to Hyderabad"
assert summary["busiest_route_seats"] == 47

# W24
r = client.patch("/bookings/111/status", json={"status": "boarded"}, headers=aarav)
checkpoint("W24", "PATCH /bookings/111/status (aarav)", r, 403)
r = client.patch("/bookings/111/status", json={"status": "completed"}, headers=conductor)
checkpoint("W24", "PATCH /bookings/111/status (completed first)", r, 400)
r = client.patch("/bookings/111/status", json={"status": "held"}, headers=conductor)
checkpoint("W24", "PATCH /bookings/111/status (held)", r, 422)
r = client.patch("/bookings/111/status", json={"status": "boarded"}, headers=conductor)
checkpoint("W24", "PATCH /bookings/111/status (boarded)", r, 200, {"status": r.json()["status"]})
assert r.json()["status"] == "boarded"
r = client.patch("/bookings/111/status", json={"status": "boarded"}, headers=conductor)
checkpoint("W24", "PATCH /bookings/111/status (repeat boarded)", r, 400)
r = client.patch("/bookings/111/status", json={"status": "completed"}, headers=conductor)
checkpoint("W24", "PATCH /bookings/111/status (completed)", r, 200, {"status": r.json()["status"]})
assert r.json()["status"] == "completed"
r = client.post("/bookings/111/cancel", headers=aarav)
checkpoint("W24", "POST /bookings/111/cancel", r, 400)

# W25
for booking_id, email, expected_refund in [
    (3, "dev@mail.test", 740),
    (18, "ishaan@mail.test", 2034),
    (1, "rohan@mail.test", 0),
    (6, "kabir@mail.test", 0),
]:
    headers = login(email)
    r = client.post(f"/bookings/{booking_id}/cancel", headers=headers)
    checkpoint(f"W25 booking {booking_id}", f"POST /bookings/{booking_id}/cancel", r, 200, r.json())
    assert r.json()["refund_inr"] == expected_refund
r = client.post("/bookings/1/cancel", headers=login("rohan@mail.test"))
checkpoint("W25", "POST /bookings/1/cancel (repeat)", r, 400)
r = client.post("/bookings/2/cancel", headers=login("rohan@mail.test"))
checkpoint("W25", "POST /bookings/2/cancel (not owner)", r, 403)

# W26
r = client.get("/bookings?status=held", headers=ops)
page = r.json()
checkpoint("W26", "GET /bookings?status=held (ops)", r, 200, {"total": page["total"], "ids": ids(page)})
assert page["total"] == 5
assert ids(page) == [38, 112, 113, 114, 115]

# W27
r = client.get("/bookings", headers=aarav)
page = r.json()
checkpoint("W27", "GET /bookings (aarav)", r, 200, {"total": page["total"], "ids": ids(page)})
assert page["total"] == 15
assert ids(page) == [22, 27, 28, 35, 41, 62, 72, 82, 91, 106]
r = client.get("/bookings", headers=conductor)
checkpoint("W27", "GET /bookings (conductor)", r, 403)
r = client.get("/bookings", headers=ops)
checkpoint("W27", "GET /bookings (ops)", r, 200, {"total": r.json()["total"]})
assert r.json()["total"] == 115

# W28
r = client.get("/operator/summary", headers=ops)
summary = r.json()
checkpoint("W28", "GET /operator/summary (ops)", r, 200, summary)
assert summary["revenue_inr"] == 180771
assert summary["bookings_by_status"] == {
    "confirmed": 59,
    "cancelled": 34,
    "held": 5,
    "completed": 17,
}
assert summary["busiest_route"] == "Bengaluru to Hyderabad"
assert summary["busiest_route_seats"] == 45

# Additional security, CORS, and ledger checks
valid_token = aarav["Authorization"].split(" ", 1)[1]
segments = valid_token.split(".")
tampered_signature = segments[0] + "." + segments[1] + "." + ("A" if segments[2][-1] != "A" else "B") + segments[2][1:]
r = client.get("/auth/me", headers={"Authorization": f"Bearer {tampered_signature}"})
checkpoint("EXTRA", "GET /auth/me (altered signature)", r, 401)
payload = json.loads(base64.urlsafe_b64decode(segments[1] + "=" * (-len(segments[1]) % 4)))
payload["role"] = "operator"
altered_payload = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
tampered_payload = segments[0] + "." + altered_payload + "." + segments[2]
r = client.get("/auth/me", headers={"Authorization": f"Bearer {tampered_payload}"})
checkpoint("EXTRA", "GET /auth/me (altered payload)", r, 401)

r = client.options(
    "/bookings",
    headers={
        "Origin": "http://localhost:5500",
        "Access-Control-Request-Method": "POST",
    },
)
checkpoint("EXTRA", "OPTIONS /bookings (allowed origin)", r, 200, r.headers.get("access-control-allow-origin"))
assert r.headers.get("access-control-allow-origin") == "http://localhost:5500"
r = client.options(
    "/bookings",
    headers={
        "Origin": "http://evil.test",
        "Access-Control-Request-Method": "POST",
    },
)
checkpoint("EXTRA", "OPTIONS /bookings (evil origin)", r, 400)
assert "access-control-allow-origin" not in r.headers

from db import SessionLocal
from models import LedgerEntry

db = SessionLocal()
try:
    ledger_count = db.query(LedgerEntry).count()
    refund_count = db.query(LedgerEntry).filter(LedgerEntry.entry_type == "refund").count()
finally:
    db.close()
print(f"EXTRA database ledger count -> {ledger_count} (refunds={refund_count})")
assert ledger_count == 105
assert refund_count == 14

# C1
from algo import (
    duplicate_bookings,
    merge_sorted,
    pairs_for_budget_hashed,
    pairs_for_budget_nested,
    second_highest_fare,
)
from llm_client import cosine_similarity
from seed_data import build

assert merge_sorted([100, 540, 1320], [375, 540, 900]) == [100, 375, 540, 540, 900, 1320]
assert merge_sorted([], [5]) == [5]
assert merge_sorted(
    [(1, "a"), (2, "c")],
    [(1, "b"), (2, "b")],
    key=lambda t: t[0],
) == [(1, "a"), (1, "b"), (2, "c"), (2, "b")]
assert second_highest_fare([920, 700, 920, 690, 700]) == 700
assert second_highest_fare([500, 500]) is None
assert second_highest_fare([]) is None
assert duplicate_bookings([
    {"passenger_id": 1, "trip_id": 2},
    {"passenger_id": 1, "trip_id": 2},
    {"passenger_id": 1, "trip_id": 2},
    {"passenger_id": 3, "trip_id": 2},
]) == [(1, 2)]

seed_data = build()
fares = [trip["fare_inr"] for trip in seed_data["trips"]]
assert second_highest_fare(fares) == 1500
assert duplicate_bookings(seed_data["bookings"]) == [
    (6, 15),
    (15, 48),
    (18, 47),
    (20, 43),
]
nested_1000, nested_1000_count = pairs_for_budget_nested(fares, 1000)
hashed_1000, hashed_1000_count = pairs_for_budget_hashed(fares, 1000)
assert nested_1000 == [(0, 25), (2, 24), (23, 42), (27, 42)]
assert hashed_1000 == [(0, 25), (2, 24), (23, 42), (27, 42)]
assert nested_1000_count == 1225
assert hashed_1000_count == 50

expected_pairs_1500 = [
    (0, 34),
    (2, 33),
    (17, 29),
    (20, 30),
    (20, 43),
    (25, 40),
    (35, 45),
    (35, 47),
    (42, 44),
    (45, 46),
    (46, 47),
]
nested_1500, nested_1500_count = pairs_for_budget_nested(fares, 1500)
hashed_1500, hashed_1500_count = pairs_for_budget_hashed(fares, 1500)
assert nested_1500 == expected_pairs_1500
assert hashed_1500 == expected_pairs_1500
assert nested_1500_count == 1225
assert hashed_1500_count == 50

# C2
r = client.get(
    "/routes/1/timetable",
    params={"operator_a": "Coastline Express", "operator_b": "Highway Kings"},
)
checkpoint("C2", "GET /routes/1/timetable", r, 200, r.json())
assert [item["trip_id"] for item in r.json()] == [2, 3, 4, 5]
assert [item["operator"] for item in r.json()] == [
    "Highway Kings",
    "Coastline Express",
    "Highway Kings",
    "Coastline Express",
]
r = client.get(
    "/routes/1/timetable",
    params={"operator_a": "Highway Kings", "operator_b": "Coastline Express"},
)
checkpoint("C2", "GET /routes/1/timetable (swapped)", r, 200, r.json())
assert [item["trip_id"] for item in r.json()] == [2, 3, 4, 5]
r = client.get(
    "/routes/1/timetable",
    params={"operator_a": "Highway Kings", "operator_b": "Nobody"},
)
checkpoint("C2", "GET /routes/1/timetable (no second operator)", r, 200, r.json())
assert [item["trip_id"] for item in r.json()] == [2, 4]
r = client.get(
    "/routes/999/timetable",
    params={"operator_a": "Coastline Express", "operator_b": "Highway Kings"},
)
checkpoint("C2", "GET /routes/999/timetable", r, 404)
r = client.get("/routes/1/timetable", params={"operator_a": "Coastline Express"})
checkpoint("C2", "GET /routes/1/timetable (missing operator_b)", r, 422)

# C3
for query_text, expected_status, expected_total, expected_ids in [
    ("Pune to Goa under 800", 200, 2, [42, 43]),
    ("I need an AC sleeper from Mumbai to Goa below INR 1,200", 200, 0, []),
    ("non ac bus Hyderabad to Pune", 200, 2, [47, 48]),
    ("anything leaving Chennai", 200, 4, [7, 8, 9, 10]),
    ("cheap bus to Bengaluru within 600 rupees", 200, 3, [8, 9, 10]),
    ("hello there", 502, None, None),
    ("Delhi to Jaipur under 500", 502, None, None),
]:
    r = client.post("/ai/search", json={"query": query_text})
    checkpoint("C3", f"POST /ai/search {query_text}", r, expected_status, r.json())
    if expected_status == 200:
        assert r.json()["total"] == expected_total
        assert [trip["id"] for trip in r.json()["trips"]] == expected_ids

# C4 cosine
cosine_cases = [
    ([1.0, 0.0], [1.0, 0.0], 1.0),
    ([1.0, 0.0], [0.0, 1.0], 0.0),
    ([1.0, 1.0], [1.0, 1.0], 1.0),
    ([1.0, 0.0], [-1.0, 0.0], -1.0),
    ([0.0, 0.0], [1.0, 1.0], 0.0),
]
for a, b, expected in cosine_cases:
    assert math.isclose(cosine_similarity(a, b), expected, abs_tol=1e-9)

advisory_cases = {
    "refund for cancelling a ticket": [(1, 0.4042), (3, 0.3397), (8, 0.2981)],
    "luggage kg allowance": [(2, 0.6236), (6, 0.2722), (3, 0.2265)],
    "pay seat hold within minutes": [(5, 0.6025), (7, 0.2683), (3, 0.2631)],
    "child ticket": [(7, 0.4243), (3, 0.2774), (8, 0.1826)],
}
for query_text, expected in advisory_cases.items():
    r = client.get("/advisories/search", params={"q": query_text})
    checkpoint("C4", f"GET /advisories/search?q={query_text}", r, 200, r.json())
    actual = [(item["id"], item["score"]) for item in r.json()]
    assert [item[0] for item in actual] == [item[0] for item in expected]
    for (_, actual_score), (_, expected_score) in zip(actual, expected):
        assert abs(actual_score - expected_score) < 0.0005

r = client.get("/advisories/search", params={"q": "ab"})
checkpoint("C4", "GET /advisories/search?q=ab", r, 422)

print("ALL PART A, B, AND C CHECKPOINTS PASSED!")