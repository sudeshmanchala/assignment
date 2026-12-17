import time
from typing import Dict, List

from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Notification Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

NOTIFICATIONS: Dict[str, List[dict]] = {
    "u1": [
        {
            "notification_id": "n1",
            "title": "Welcome to StreamFlix!",
            "message": "Hi Alice, your Premium 4K plan is active.",
            "created_at": int(time.time()) - 86400,
        }
    ]
}


class NotifyRequest(BaseModel):
    user_id: str
    title: str
    message: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "notification-service"}


@app.post("/notify", status_code=201)
def send_notification(req: NotifyRequest):
    user_notifs = NOTIFICATIONS.setdefault(req.user_id, [])
    item = {
        "notification_id": f"n{len(user_notifs) + 1}",
        "title": req.title,
        "message": req.message,
        "created_at": int(time.time()),
    }
    user_notifs.append(item)
    return item


@app.get("/notifications/{user_id}")
def get_notifications(user_id: str):
    return {"user_id": user_id, "notifications": NOTIFICATIONS.get(user_id, [])}
