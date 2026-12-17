import os
import time
from typing import Dict, List

import httpx
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Playback History Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CATALOG_SERVICE_URL = os.getenv("CATALOG_SERVICE_URL", "http://catalog-service:8004")

HISTORY: Dict[str, List[dict]] = {
    "p1": [
        {"movie_id": "m1", "progress_sec": 3600, "completed": False, "updated_at": int(time.time()) - 3600},
    ]
}


class PlayEventRequest(BaseModel):
    profile_id: str
    movie_id: str
    progress_sec: int = 0
    completed: bool = False


@app.get("/health")
def health():
    return {"status": "ok", "service": "history-service"}


@app.post("/history/play", status_code=201)
async def record_playback(req: PlayEventRequest):
    async with httpx.AsyncClient(timeout=3.0) as client:
        try:
            resp = await client.get(f"{CATALOG_SERVICE_URL}/movies/{req.movie_id}")
            if resp.status_code == 404:
                raise HTTPException(status_code=404, detail="Movie not found")
        except httpx.HTTPError:
            pass

    entries = HISTORY.setdefault(req.profile_id, [])
    for entry in entries:
        if entry["movie_id"] == req.movie_id:
            entry["progress_sec"] = req.progress_sec
            entry["completed"] = req.completed
            entry["updated_at"] = int(time.time())
            return entry

    new_entry = {
        "movie_id": req.movie_id,
        "progress_sec": req.progress_sec,
        "completed": req.completed,
        "updated_at": int(time.time()),
    }
    entries.append(new_entry)
    return new_entry


@app.get("/history/{profile_id}")
def get_history(profile_id: str):
    return {"profile_id": profile_id, "history": HISTORY.get(profile_id, [])}
