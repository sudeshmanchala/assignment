import os
from typing import Dict, List

import httpx
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Watchlist Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CATALOG_SERVICE_URL = os.getenv("CATALOG_SERVICE_URL", "http://catalog-service:8004")

WATCHLISTS: Dict[str, List[str]] = {
    "p1": ["m1", "m3"],
    "p2": ["m4"],
}


class WatchlistItemRequest(BaseModel):
    profile_id: str
    movie_id: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "watchlist-service"}


@app.post("/watchlist", status_code=201)
async def add_to_watchlist(req: WatchlistItemRequest):
    async with httpx.AsyncClient(timeout=3.0) as client:
        try:
            resp = await client.get(f"{CATALOG_SERVICE_URL}/movies/{req.movie_id}")
            if resp.status_code == 404:
                raise HTTPException(status_code=404, detail="Movie not found")
        except httpx.HTTPError:
            pass

    items = WATCHLISTS.setdefault(req.profile_id, [])
    if req.movie_id not in items:
        items.append(req.movie_id)
    return {"profile_id": req.profile_id, "watchlist": items}


@app.get("/watchlist/{profile_id}")
def get_watchlist(profile_id: str):
    return {"profile_id": profile_id, "watchlist": WATCHLISTS.get(profile_id, [])}


@app.delete("/watchlist/{profile_id}/{movie_id}")
def remove_from_watchlist(profile_id: str, movie_id: str):
    items = WATCHLISTS.get(profile_id, [])
    if movie_id not in items:
        raise HTTPException(status_code=404, detail="Movie not in watchlist")
    items.remove(movie_id)
    return {"profile_id": profile_id, "watchlist": items}
