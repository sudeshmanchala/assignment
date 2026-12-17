from typing import Dict, Optional

from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="User Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

USERS: Dict[str, dict] = {
    "u1": {"user_id": "u1", "email": "alice@ott.com", "name": "Alice", "country": "IN"},
    "u2": {"user_id": "u2", "email": "bob@ott.com", "name": "Bob", "country": "US"},
}


class CreateUserRequest(BaseModel):
    user_id: Optional[str] = None
    email: str
    name: str
    country: str = "IN"


class UpdateUserRequest(BaseModel):
    name: Optional[str] = None
    country: Optional[str] = None


@app.get("/health")
def health():
    return {"status": "ok", "service": "user-service"}


@app.get("/users")
def list_users():
    return {"users": list(USERS.values())}


@app.post("/users", status_code=201)
def create_user(req: CreateUserRequest):
    uid = req.user_id or f"u{len(USERS) + 1}"
    if uid in USERS:
        return USERS[uid]
    USERS[uid] = {"user_id": uid, "email": req.email, "name": req.name, "country": req.country}
    return USERS[uid]


@app.get("/users/{user_id}")
def get_user(user_id: str):
    user = USERS.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.put("/users/{user_id}")
def update_user(user_id: str, req: UpdateUserRequest):
    user = USERS.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if req.name is not None:
        user["name"] = req.name
    if req.country is not None:
        user["country"] = req.country
    return user
