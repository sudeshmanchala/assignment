import os
from typing import Dict

import httpx
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Subscription Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PAYMENT_SERVICE_URL = os.getenv("PAYMENT_SERVICE_URL", "http://payment-service:8009")

PLANS = {
    "basic": {"plan_id": "basic", "name": "Basic 720p", "price": 5.99, "screens": 1},
    "standard": {"plan_id": "standard", "name": "Standard 1080p", "price": 11.99, "screens": 2},
    "premium": {"plan_id": "premium", "name": "Premium 4K", "price": 17.99, "screens": 4},
}

SUBSCRIPTIONS: Dict[str, dict] = {
    "u1": {"user_id": "u1", "plan_id": "premium", "status": "active", "transaction_id": "tx0"},
}


class SubscribeRequest(BaseModel):
    user_id: str
    plan_id: str
    payment_method: str = "card"


@app.get("/health")
def health():
    return {"status": "ok", "service": "subscription-service"}


@app.get("/plans")
def list_plans():
    return {"plans": list(PLANS.values())}


@app.post("/subscribe", status_code=201)
async def subscribe(req: SubscribeRequest):
    plan = PLANS.get(req.plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            pay_resp = await client.post(
                f"{PAYMENT_SERVICE_URL}/pay",
                json={
                    "user_id": req.user_id,
                    "amount": plan["price"],
                    "description": f"{plan['name']} subscription",
                    "payment_method": req.payment_method,
                },
            )
            pay_resp.raise_for_status()
            payment_data = pay_resp.json()
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Payment failed: {exc}")

    SUBSCRIPTIONS[req.user_id] = {
        "user_id": req.user_id,
        "plan_id": req.plan_id,
        "status": "active",
        "transaction_id": payment_data.get("transaction_id"),
    }
    return SUBSCRIPTIONS[req.user_id]


@app.get("/status/{user_id}")
def get_subscription_status(user_id: str):
    sub = SUBSCRIPTIONS.get(user_id)
    if not sub:
        return {"user_id": user_id, "status": "inactive", "plan_id": None}
    return sub
