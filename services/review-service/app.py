import os
from typing import List

import httpx
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Review Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CATALOG_SERVICE_URL = os.getenv("CATALOG_SERVICE_URL", "http://catalog-service:8004")

REVIEWS: List[dict] = [
    {"review_id": "r1", "movie_id": "m1", "user_id": "u1", "rating": 5, "comment": "Mind-bending masterpiece!"},
    {"review_id": "r2", "movie_id": "m2", "user_id": "u2", "rating": 5, "comment": "Amazing visuals and soundtrack."},
]


class CreateReviewRequest(BaseModel):
    movie_id: str
    user_id: str
    rating: int = Field(..., ge=1, le=5)
    comment: str


@app.get("/health")
def health():
    return {"status": "ok", "service": "review-service"}


@app.post("/reviews", status_code=201)
async def create_review(req: CreateReviewRequest):
    async with httpx.AsyncClient(timeout=3.0) as client:
        try:
            resp = await client.get(f"{CATALOG_SERVICE_URL}/movies/{req.movie_id}")
            if resp.status_code == 404:
                raise HTTPException(status_code=404, detail="Movie not found")
        except httpx.HTTPError:
            pass

    review = {
        "review_id": f"r{len(REVIEWS) + 1}",
        "movie_id": req.movie_id,
        "user_id": req.user_id,
        "rating": req.rating,
        "comment": req.comment,
    }
    REVIEWS.append(review)
    return review


@app.get("/reviews/movie/{movie_id}")
def get_movie_reviews(movie_id: str):
    items = [r for r in REVIEWS if r["movie_id"] == movie_id]
    avg_rating = round(sum(r["rating"] for r in items) / len(items), 2) if items else 0.0
    return {"movie_id": movie_id, "average_rating": avg_rating, "reviews": items}
