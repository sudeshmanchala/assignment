import os
from typing import Optional

import httpx
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Search Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CATALOG_SERVICE_URL = os.getenv("CATALOG_SERVICE_URL", "http://catalog-service:8004")


@app.get("/health")
def health():
    return {"status": "ok", "service": "search-service"}


@app.get("/search")
async def search_movies(
    q: Optional[str] = None,
    genre: Optional[str] = None,
    year: Optional[int] = None,
):
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{CATALOG_SERVICE_URL}/movies")
            resp.raise_for_status()
            movies = resp.json().get("movies", [])
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=503, detail=f"Catalog service unavailable: {exc}")

    results = movies
    if q:
        q_lower = q.lower()
        results = [m for m in results if q_lower in m["title"].lower() or q_lower in m["genre"].lower()]
    if genre:
        results = [m for m in results if m["genre"].lower() == genre.lower()]
    if year is not None:
        results = [m for m in results if m["year"] == year]

    return {"count": len(results), "results": results}
