import math
import os

from pydantic import BaseModel

from mock_llm import mock_parse_trip_request


class TripQuery(BaseModel):
    origin: str | None = None
    destination: str | None = None
    max_fare_inr: int | None = None
    bus_type: str | None = None


def extract_trip_query(text: str) -> TripQuery:
    llm_mode = os.getenv("LLM_MODE", "mock").lower()
    if llm_mode == "mock":
        raw = mock_parse_trip_request(text)
        if not raw or not raw.strip():
            raise ValueError("Empty model reply")
        return TripQuery.model_validate_json(raw)
    if llm_mode == "gemini":
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=text,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=TripQuery,
                system_instruction="Extract origin, destination, max_fare_inr, and bus_type from the bus trip search query. Use null for missing fields.",
            ),
        )
        if not response.text or not response.text.strip():
            raise ValueError("Empty model reply")
        return TripQuery.model_validate_json(response.text)
    raw = mock_parse_trip_request(text)
    if not raw or not raw.strip():
        raise ValueError("Empty model reply")
    return TripQuery.model_validate_json(raw)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(y * y for y in b))
    if mag_a == 0.0 or mag_b == 0.0:
        return 0.0
    return dot / (mag_a * mag_b)
