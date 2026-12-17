import os
import time
from typing import List

import httpx
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Payment Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

NOTIFICATION_SERVICE_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://notification-service:8012")

TRANSACTIONS: List[dict] = [
    {
        "transaction_id": "tx0",
        "user_id": "u1",
        "amount": 17.99,
        "description": "Premium 4K subscription",
        "payment_method": "card",
        "status": "succeeded",
        "created_at": int(time.time()) - 86400,
    }
]


class PaymentRequest(BaseModel):
    user_id: str
    amount: float
    description: str
    payment_method: str = "card"


@app.get("/health")
def health():
    return {"status": "ok", "service": "payment-service"}


@app.post("/pay", status_code=201)
async def process_payment(req: PaymentRequest):
    tx = {
        "transaction_id": f"tx{len(TRANSACTIONS)}",
        "user_id": req.user_id,
        "amount": req.amount,
        "description": req.description,
        "payment_method": req.payment_method,
        "status": "succeeded",
        "created_at": int(time.time()),
    }
    TRANSACTIONS.append(tx)

    async with httpx.AsyncClient(timeout=3.0) as client:
        try:
            await client.post(
                f"{NOTIFICATION_SERVICE_URL}/notify",
                json={
                    "user_id": req.user_id,
                    "title": "Payment Receipt",
                    "message": f"Charged ${req.amount:.2f} for {req.description} ({tx['transaction_id']}).",
                },
            )
        except httpx.HTTPError:
            pass

    return tx


@app.get("/transactions/{user_id}")
def get_transactions(user_id: str):
    items = [t for t in TRANSACTIONS if t["user_id"] == user_id]
    return {"user_id": user_id, "transactions": items}
