from pydantic import BaseModel, ConfigDict, Field
from llm_client import TripQuery


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=8)
    full_name: str


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str


class TripOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    origin: str
    destination: str
    operator: str
    departure_at: str
    bus_type: str
    fare_inr: int
    seats_left: int


class TripPageOut(BaseModel):
    items: list[TripOut]
    total: int
    page: int
    limit: int


class TimetableItemOut(BaseModel):
    trip_id: int
    operator: str
    departure_at: str


class AISearchRequest(BaseModel):
    query: str


class AISearchResponse(BaseModel):
    parsed: TripQuery
    total: int
    trips: list[TripOut]


class AdvisoryMatchOut(BaseModel):
    id: int
    title: str
    score: float


class BookingCreate(BaseModel):
    trip_id: int
    seats: int = Field(..., ge=1, le=6)


class BookingStatusUpdate(BaseModel):
    status: str


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trip_id: int
    passenger_id: int
    seats: int
    amount_inr: int
    status: str
    created_at: str


class BookingPageOut(BaseModel):
    items: list[BookingOut]
    total: int
    page: int
    limit: int


class BookingCancelOut(BaseModel):
    id: int
    status: str
    refund_inr: int


class OperatorSummaryOut(BaseModel):
    revenue_inr: int
    bookings_by_status: dict[str, int]
    busiest_route: str | None
    busiest_route_seats: int


class ReleaseHoldsOut(BaseModel):
    released: int
    booking_ids: list[int]