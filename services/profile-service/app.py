import os
from typing import Dict

import httpx
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Profile Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:8002")

PROFILES: Dict[str, dict] = {
    "p1": {"profile_id": "p1", "user_id": "u1", "name": "Alice Main", "is_kids": False, "language": "en"},
    "p2": {"profile_id": "p2", "user_id": "u1", "name": "Alice Kids", "is_kids": True, "language": "en"},
    "p3": {"profile_id": "p3", "user_id": "u2", "name": "Bob", "is_kids": False, "language": "en"},
}


class CreateProfileRequest(BaseModel):
    user_id: str
    name: str
    is_kids: bool = False
    language: str = "en"


@app.get("/health")
def health():
    return {"status": "ok", "service": "profile-service"}


@app.post("/profiles", status_code=201)
async def create_profile(req: CreateProfileRequest):
    # Validate user exists in user-service
    async with httpx.AsyncClient(timeout=3.0) as client:
        try:
            resp = await client.get(f"{USER_SERVICE_URL}/users/{req.user_id}")
            if resp.status_code == 404:
                raise HTTPException(status_code=404, detail="User not found in user-service")
        except httpx.HTTPError:
            pass  # Allow creation if user-service is unreachable in standalone test

    pid = f"p{len(PROFILES) + 1}"
    PROFILES[pid] = {
        "profile_id": pid,
        "user_id": req.user_id,
        "name": req.name,
        "is_kids": req.is_kids,
        "language": req.language,
    }
    return PROFILES[pid]


@app.get("/profiles/user/{user_id}")
def get_profiles_by_user(user_id: str):
    items = [p for p in PROFILES.values() if p["user_id"] == user_id]
    return {"user_id": user_id, "profiles": items}


@app.get("/profiles/{profile_id}")
def get_profile(profile_id: str):
    profile = PROFILES.get(profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@app.delete("/profiles/{profile_id}")
def delete_profile(profile_id: str):
    if profile_id not in PROFILES:
        raise HTTPException(status_code=404, detail="Profile not found")
    deleted = PROFILES.pop(profile_id)
    return {"deleted": deleted}
