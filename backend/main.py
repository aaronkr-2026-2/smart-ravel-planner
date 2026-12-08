import asyncio
import json
import math
import os
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Project folders
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent

# Papka nomi "frontend" yoki "fronted" bo'lishi mumkin - qaysi biri bor bo'lsa, o'shani oladi
FRONTEND_DIR = next(
    (BASE_DIR / name for name in ("frontend", "fronted") if (BASE_DIR / name).is_dir()),
    BASE_DIR / "fronted",
)
DATABASE_PATH = Path(__file__).with_name("travel.db")

# ---------------------------------------------------------------------------
# Environment variables
# ---------------------------------------------------------------------------
load_dotenv(BASE_DIR / ".env")
GEOAPIFY_API_KEY = os.getenv("GEOAPIFY_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
# Model nomini .env orqali o'zgartirish mumkin (GEMINI_MODEL=...)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Smart Travel Planner",
    description="Smart travel planning",
    version="1.3.0",
)

app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class TravelRequest(BaseModel):
    destination: str = Field(min_length=2)
    start_date: date
    end_date: date
    budget: float = Field(gt=0)
    travelers: int = Field(ge=1)
    travel_style: str = Field(min_length=2)


# ---------------------------------------------------------------------------
# Activities by travel style
# ---------------------------------------------------------------------------
ACTIVITIES = {
    "adventure": [
        "Explore famous natural attractions",
        "Try an outdoor adventure activity",
        "Discover hidden places and local landscapes",
        "Enjoy hiking and outdoor exploration",
        "Visit a beautiful viewpoint",
    ],
    "luxury": [
        "Enjoy a relaxing day at a luxury resort",
        "Visit premium restaurants and cafes",
        "Explore exclusive attractions",
        "Enjoy a spa and wellness experience",
        "Discover the city's finest shopping areas",
    ],
    "budget": [
        "Explore free local attractions",
        "Visit local markets and street food areas",
        "Discover historical streets and landmarks",
        "Enjoy affordable local activities",
        "Explore public parks and cultural areas",
    ],
    "culture": [
        "Visit historical landmarks and museums",
        "Discover local traditions and culture",
        "Explore traditional markets",
        "Try authentic local food",
        "Visit cultural and historical attractions",
    ],
    "relaxation": [
        "Enjoy a relaxing day at the beach",
        "Visit a peaceful park or garden",
        "Explore local cafes",
        "Enjoy a wellness activity",
        "Spend time exploring beautiful scenery",
    ],
}


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# ---------------------------------------------------------------------------
# Basic routes
# ---------------------------------------------------------------------------
@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# ---------------------------------------------------------------------------
# Generate travel plan
# ---------------------------------------------------------------------------
@app.post("/plan")
def create_travel_plan(request: TravelRequest):
    if request.end_date < request.start_date:
        raise HTTPException(
            status_code=400,
            detail="End date must be after start date.",
        )

    duration = (request.end_date - request.start_date).days + 1

    if duration > 30:
        raise HTTPException(
            status_code=400,
            detail="For now, trips can be up to 30 days.",
        )

    style = request.travel_style.lower().strip()
    activities = ACTIVITIES.get(style, ACTIVITIES["culture"])

    budget_breakdown = {
        "transport": round(request.budget * 0.25, 2),
        "accommodation": round(request.budget * 0.30, 2),
        "food": round(request.budget * 0.25, 2),
        "attractions": round(request.budget * 0.10, 2),
        "other": round(request.budget * 0.10, 2),
    }

    daily_budget = request.budget / duration
    daily_budget_per_person = daily_budget / request.travelers

    daily_itinerary = []

    for day_number in range(duration):
        current_date = request.start_date + timedelta(days=day_number)
        activity = activities[day_number % len(activities)]

        daily_itinerary.append({
            "day": day_number + 1,
            "date": current_date.isoformat(),
            "title": f"Day {day_number + 1}: Explore {request.destination}",
            "description": activity,
            "activities": [
                activity,
                "Explore local food and restaurants",
                "Enjoy free time and discover the area",
            ],
        })

    return {
        "message": "Travel plan generated successfully!",
        "destination": request.destination,
        "duration": duration,
        "travelers": request.travelers,
        "total_budget": request.budget,
        "daily_budget": round(daily_budget, 2),
        "daily_budget_per_person": round(daily_budget_per_person, 2),
        "budget_breakdown": budget_breakdown,
        "travel_style": style,
        "daily_itinerary": daily_itinerary,
    }


# ---------------------------------------------------------------------------
# SQLite endpoints
# ---------------------------------------------------------------------------
@app.get("/cities")
def get_cities():
    connection = get_db_connection()

    try:
        cities = connection.execute("""
            SELECT id, name, description
            FROM cities
            ORDER BY name
        """).fetchall()

        return [dict(city) for city in cities]

    finally:
        connection.close()


@app.get("/attractions")
def get_attractions(city: str):
    connection = get_db_connection()

    try:
        attractions = connection.execute("""
            SELECT attractions.id,
                   attractions.name,
                   attractions.category,
                   attractions.description,
                   cities.name AS city
            FROM attractions
            JOIN cities ON attractions.city_id = cities.id
            WHERE cities.name = ?
            ORDER BY attractions.name
        """, (city,)).fetchall()

        return [dict(place) for place in attractions]

    finally:
        connection.close()


# ---------------------------------------------------------------------------
# Helpers for /search-attractions
# ---------------------------------------------------------------------------
async def get_place_image(client, place_name, semaphore):
    """Wikipedia'dan joy rasmini oladi. Xato bo'lsa None qaytaradi."""
    async with semaphore:
        try:
            response = await client.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": place_name,
                    "gsrlimit": 1,
                    "prop": "pageimages",
                    "piprop": "thumbnail",
                    "pithumbsize": 600,
                    "format": "json",
                },
            )
            response.raise_for_status()
            pages = response.json().get("query", {}).get("pages", {})

            for page in pages.values():
                return page.get("thumbnail", {}).get("source")

        except Exception:
            return None

    return None


def create_basic_itinerary(attractions, trip_days):
    """AI ishlamasa: joylarni kunlarga teng bo'lib chiqadi."""
    names = [place["name"] for place in attractions]
    if not names:
        return []

    per_day = math.ceil(len(names) / trip_days)
    days = []

    for index in range(trip_days):
        chunk = names[index * per_day:(index + 1) * per_day]
        if chunk:
            days.append({
                "day": len(days) + 1,
                "title": f"Explore {chunk[0]} and nearby places",
                "places": chunk,
            })

    return days


def clean_ai_itinerary(ai_data, attractions, trip_days):
    """AI javobini tekshiradi: faqat mavjud joylar, takrorlarsiz, kunlar soni to'g'ri."""
    name_lookup = {place["name"].lower(): place["name"] for place in attractions}
    used = set()
    days = []

    for raw_day in (ai_data.get("days") or [])[:trip_days]:
        places = []

        for raw_name in raw_day.get("places") or []:
            if isinstance(raw_name, dict):
                raw_name = raw_name.get("name", "")

            real_name = name_lookup.get(str(raw_name).lower().strip())

            if real_name and real_name not in used:
                used.add(real_name)
                places.append(real_name)

        if places:
            days.append({
                "day": len(days) + 1,
                "title": str(raw_day.get("title") or f"Day {len(days) + 1}"),
                "places": places,
            })

    if not days:
        return []

    # AI ishlatmay qolgan joylarni kunlarga navbat bilan qo'shamiz
    leftovers = [p["name"] for p in attractions if p["name"] not in used]
    for index, name in enumerate(leftovers):
        days[index % len(days)]["places"].append(name)

    return days


async def create_ai_itinerary(client, city, country, trip_days, attractions):
    """Gemini bilan reja tuzadi. Xato bo'lsa None qaytaradi (sayt ishlashda davom etadi)."""
    if not GEMINI_API_KEY:
        return None

    places_text = json.dumps(
        [
            {"name": p["name"], "lat": p["latitude"], "lon": p["longitude"]}
            for p in attractions
        ],
        ensure_ascii=False,
    )

    prompt = f"""
    You are a professional travel planner.

    Create a {trip_days}-day travel itinerary for {city}, {country}.

    Available attractions:
    {places_text}

    Rules:
    - Decide how many places to visit each day.
    - Consider geographical distance and travel time.
    - Avoid overcrowded days.
    - Use only the attractions provided, with the exact same names.
    - Use each attraction only once.
    - Include all suitable attractions.
    - Return valid JSON only.

    JSON format:
    {{
      "days": [
        {{
          "day": 1,
          "title": "Day title",
          "places": ["Place name"]
        }}
      ]
    }}
    """

    try:
        response = await client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
            params={"key": GEMINI_API_KEY},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            },
        )
        response.raise_for_status()

        ai_text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        ai_data = json.loads(ai_text)

        return clean_ai_itinerary(ai_data, attractions, trip_days) or None

    except Exception as error:
        print("GEMINI ERROR:", type(error).__name__, str(error)[:300])
        return None


# ---------------------------------------------------------------------------
# Search attractions (Geoapify + Wikipedia + Gemini)
# ---------------------------------------------------------------------------
@app.get("/search-attractions")
async def search_attractions(city: str, departure: str, return_date: str):
    try:
        start_date = date.fromisoformat(departure)
        end_date = date.fromisoformat(return_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid travel dates.")

    trip_days = (end_date - start_date).days + 1

    if trip_days < 1 or trip_days > 30:
        raise HTTPException(
            status_code=400,
            detail="Travel duration must be between 1 and 30 days.",
        )

    if not GEOAPIFY_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Geoapify API key is not configured.",
        )

    async with httpx.AsyncClient(timeout=60) as client:
        try:
            # 1) Shahar koordinatalarini topish
            geo_response = await client.get(
                "https://api.geoapify.com/v1/geocode/search",
                params={
                    "text": city,
                    "format": "json",
                    "limit": 1,
                    "apiKey": GEOAPIFY_API_KEY,
                },
            )
            geo_response.raise_for_status()
            geo_data = geo_response.json()

            if not geo_data.get("results"):
                raise HTTPException(status_code=404, detail="City not found.")

            location = geo_data["results"][0]
            lat = location["lat"]
            lon = location["lon"]

            # 2) Turistik joylarni qidirish
            places_response = await client.get(
                "https://api.geoapify.com/v2/places",
                params={
                    "categories": "tourism",
                    "filter": f"circle:{lon},{lat},10000",
                    "bias": f"proximity:{lon},{lat}",
                    "limit": 20,
                    "lang": "en",
                    "apiKey": GEOAPIFY_API_KEY,
                },
            )
            places_response.raise_for_status()
            places_data = places_response.json()

            # Nomli va takrorlanmagan joylarni yig'ish
            raw_places = []
            seen_names = set()

            for feature in places_data.get("features", []):
                properties = feature.get("properties", {})
                name = properties.get("name")

                if name and name.lower() not in seen_names:
                    seen_names.add(name.lower())
                    raw_places.append(properties)

            # 3) Rasmlarni bir vaqtda olish (ketma-ket emas, shuning uchun tez)
            semaphore = asyncio.Semaphore(5)
            images = await asyncio.gather(*[
                get_place_image(client, properties["name"], semaphore)
                for properties in raw_places
            ])

            attractions = [
                {
                    "name": properties["name"],
                    "category": properties.get("categories", []),
                    "address": properties.get("formatted", ""),
                    "latitude": properties.get("lat"),
                    "longitude": properties.get("lon"),
                    "image": image,
                }
                for properties, image in zip(raw_places, images)
            ]

            city_name = location.get("city") or city
            country_name = location.get("country", "")

            # 4) AI reja (xato bo'lsa oddiy reja ishlatiladi)
            days = await create_ai_itinerary(
                client, city_name, country_name, trip_days, attractions
            )
            ai_generated = days is not None

            if not days:
                days = create_basic_itinerary(attractions, trip_days)

            return {
                "city": city_name,
                "country": country_name,
                "trip_days": trip_days,
                "ai_generated": ai_generated,
                "attractions": attractions,
                "days": days,
            }

        except httpx.HTTPError as error:
            print("EXTERNAL API ERROR:", type(error).__name__)

            if getattr(error, "response", None) is not None:
                print("API STATUS:", error.response.status_code)
                print("API RESPONSE:", error.response.text[:1000])

            raise HTTPException(
                status_code=502,
                detail="External API request failed.",
            )
