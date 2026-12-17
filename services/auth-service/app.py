import base64
import hashlib
import hmac
import json
import os
import time
from typing import Dict

import httpx
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Auth Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SECRET_KEY = os.getenv("JWT_SECRET", "ott-super-secret-key")
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:8002")
NOTIFICATION_SERVICE_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://notification-service:8012")

# Seeded demo credentials (email -> {user_id, password_hash})
def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


AUTH_USERS: Dict[str, dict] = {
    "alice@ott.com": {"user_id": "u1", "name": "Alice", "password_hash": _hash_password("pass123")},
    "bob@ott.com": {"user_id": "u2", "name": "Bob", "password_hash": _hash_password("pass123")},
}


class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str


class LoginRequest(BaseModel):
    email: str
    password: str


def _create_token(user_id: str, email: str) -> str:
    payload = {"sub": user_id, "email": email, "exp": int(time.time()) + 86400}
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    sig = hmac.new(SECRET_KEY.encode(), payload_b64.encode(), hashlib.sha256).hexdigest()
    return f"{payload_b64}.{sig}"


def _verify_token(token: str) -> dict:
    try:
        payload_b64, sig = token.split(".", 1)
        expected_sig = hmac.new(SECRET_KEY.encode(), payload_b64.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            raise ValueError("Invalid signature")
        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode()).decode())
        if payload.get("exp", 0) < time.time():
            raise ValueError("Token expired")
        return payload
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"Invalid token: {exc}")


@app.get("/health")
def health():
    return {"status": "ok", "service": "auth-service"}


@app.post("/register", status_code=201)
async def register(req: RegisterRequest):
    if req.email in AUTH_USERS:
        raise HTTPException(status_code=409, detail="Email already registered")

    user_id = f"u{len(AUTH_USERS) + 1}"
    AUTH_USERS[req.email] = {
        "user_id": user_id,
        "name": req.name,
        "password_hash": _hash_password(req.password),
    }

    # Notify user-service and notification-service best-effort
    async with httpx.AsyncClient(timeout=3.0) as client:
        try:
            await client.post(
                f"{USER_SERVICE_URL}/users",
                json={"user_id": user_id, "email": req.email, "name": req.name},
            )
        except httpx.HTTPError:
            pass
        try:
            await client.post(
                f"{NOTIFICATION_SERVICE_URL}/notify",
                json={"user_id": user_id, "title": "Welcome to StreamFlix!", "message": f"Hi {req.name}, your account is ready."},
            )
        except httpx.HTTPError:
            pass

    token = _create_token(user_id, req.email)
    return {"user_id": user_id, "email": req.email, "token": token}


@app.post("/login")
def login(req: LoginRequest):
    record = AUTH_USERS.get(req.email)
    if not record or record["password_hash"] != _hash_password(req.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = _create_token(record["user_id"], req.email)
    return {"user_id": record["user_id"], "email": req.email, "token": token}


@app.get("/verify")
def verify(authorization: str = Header(default="")):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    token = authorization.removeprefix("Bearer ").strip()
    payload = _verify_token(token)
    return {"valid": True, "user_id": payload["sub"], "email": payload["email"]}
