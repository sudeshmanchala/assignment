from typing import Dict, Optional

from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Catalog Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MOVIES: Dict[str, dict] = {
    "m1": {
        "movie_id": "m1",
        "title": "Inception",
        "genre": "Sci-Fi",
        "year": 2010,
        "duration_min": 148,
        "stream_url": "https://cdn.streamflix.local/streams/inception.m3u8",
    },
    "m2": {
        "movie_id": "m2",
        "title": "Interstellar",
        "genre": "Sci-Fi",
        "year": 2014,
        "duration_min": 169,
        "stream_url": "https://cdn.streamflix.local/streams/interstellar.m3u8",
    },
    "m3": {
        "movie_id": "m3",
        "title": "The Dark Knight",
        "genre": "Action",
        "year": 2008,
        "duration_min": 152,
        "stream_url": "https://cdn.streamflix.local/streams/dark-knight.m3u8",
    },
    "m4": {
        "movie_id": "m4",
        "title": "Toy Story",
        "genre": "Animation",
        "year": 1995,
        "duration_min": 81,
        "stream_url": "https://cdn.streamflix.local/streams/toy-story.m3u8",
    },
    "m5": {
        "movie_id": "m5",
        "title": "Parasite",
        "genre": "Thriller",
        "year": 2019,
        "duration_min": 132,
        "stream_url": "https://cdn.streamflix.local/streams/parasite.m3u8",
    },
}


class CreateMovieRequest(BaseModel):
    title: str
    genre: str
    year: int
    duration_min: int
    stream_url: Optional[str] = None


@app.get("/health")
def health():
    return {"status": "ok", "service": "catalog-service"}


@app.get("/movies")
def list_movies(genre: Optional[str] = None):
    movies = list(MOVIES.values())
    if genre:
        movies = [m for m in movies if m["genre"].lower() == genre.lower()]
    return {"movies": movies}


@app.get("/movies/{movie_id}")
def get_movie(movie_id: str):
    movie = MOVIES.get(movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie


@app.post("/movies", status_code=201)
def add_movie(req: CreateMovieRequest):
    mid = f"m{len(MOVIES) + 1}"
    slug = req.title.lower().replace(" ", "-")
    MOVIES[mid] = {
        "movie_id": mid,
        "title": req.title,
        "genre": req.genre,
        "year": req.year,
        "duration_min": req.duration_min,
        "stream_url": req.stream_url or f"https://cdn.streamflix.local/streams/{slug}.m3u8",
    }
    return MOVIES[mid]
