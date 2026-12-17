import os

import httpx
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Recommendation Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CATALOG_SERVICE_URL = os.getenv("CATALOG_SERVICE_URL", "http://catalog-service:8004")
HISTORY_SERVICE_URL = os.getenv("HISTORY_SERVICE_URL", "http://history-service:8007")


@app.get("/health")
def health():
    return {"status": "ok", "service": "recommendation-service"}


@app.get("/recommendations/{profile_id}")
async def get_recommendations(profile_id: str):
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            catalog_resp = await client.get(f"{CATALOG_SERVICE_URL}/movies")
            catalog_resp.raise_for_status()
            all_movies = catalog_resp.json().get("movies", [])
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=503, detail=f"Catalog service unavailable: {exc}")

        watched_ids = set()
        try:
            history_resp = await client.get(f"{HISTORY_SERVICE_URL}/history/{profile_id}")
            if history_resp.status_code == 200:
                watched_ids = {item["movie_id"] for item in history_resp.json().get("history", [])}
        except httpx.HTTPError:
            pass

    watched_genres = {m["genre"] for m in all_movies if m["movie_id"] in watched_ids}
    unwatched = [m for m in all_movies if m["movie_id"] not in watched_ids]

    if watched_genres:
        recommended = [m for m in unwatched if m["genre"] in watched_genres] or unwatched
        reason = f"Based on your interest in {', '.join(sorted(watched_genres))}"
    else:
        recommended = unwatched[:3]
        reason = "Popular picks on StreamFlix"

    return {
        "profile_id": profile_id,
        "reason": reason,
        "recommendations": recommended,
    }
