import json
import random
from enum import Enum
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Mustafa Yatağan - Dummy Reviews API",
    description="AI Course Dummy Dataset API (EN & TR)",
    version="1.0.0",
)

# Allow frontend applications (React, Next.js, local HTML) to fetch data without CORS errors
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

DATA_DIR = Path(__file__).parent / "data"

# Load JSON datasets into memory at startup for instant response times
DATASETS: dict[str, list[dict[str, Any]]] = {
    "en": json.loads((DATA_DIR / "reviews_en.json").read_text(encoding="utf-8")),
    "tr": json.loads((DATA_DIR / "reviews_tr.json").read_text(encoding="utf-8")),
}


class Language(str, Enum):
    en = "en"
    tr = "tr"


class Category(str, Enum):
    all = "all"
    male = "male"
    female = "female"
    positive = "positive"
    negative = "negative"


def filter_reviews(lang: Language, category: Category) -> list[dict[str, Any]]:
    """Filter the dataset based on language and category."""
    items = DATASETS[lang.value]

    if category == Category.all:
        return items
    if category == Category.male:
        target = "Male" if lang == Language.en else "Erkek"
        return [r for r in items if r.get("gender") == target]
    if category == Category.female:
        target = "Female" if lang == Language.en else "Kadın"
        return [r for r in items if r.get("gender") == target]
    if category == Category.positive:
        return [r for r in items if r.get("rating", 0) >= 7]
    if category == Category.negative:
        return [r for r in items if r.get("rating", 0) <= 4]

    return items


@app.get("/")
def root():
    """Health check and API info endpoint."""
    return {
        "status": "active",
        "docs": "/docs",
        "endpoints": [
            "/{lang}/all",
            "/{lang}/male",
            "/{lang}/female",
            "/{lang}/positive",
            "/{lang}/negative",
            "/{lang}/{category}/random",
            "/{lang}/{category}/random/{count}",
            "/{lang}/rating/{score}",
        ],
    }


@app.get("/{lang}/rating/{score}")
def get_by_rating(lang: Language, score: int):
    """Return all reviews matching an exact rating score (1-10)."""
    if not 1 <= score <= 10:
        raise HTTPException(status_code=400, detail="Score must be between 1 and 10")
    return [r for r in DATASETS[lang.value] if r.get("rating") == score]


@app.get("/{lang}/{category}")
def get_reviews(
    lang: Language,
    category: Category,
    limit: int | None = Query(default=None, ge=1, le=100, description="Max items to return"),
    offset: int = Query(default=0, ge=0, description="Number of items to skip"),
):
    """Return filtered reviews with optional pagination."""
    filtered = filter_reviews(lang, category)
    if limit is not None:
        return filtered[offset : offset + limit]
    return filtered[offset:]


@app.get("/{lang}/{category}/random")
def get_single_random_review(lang: Language, category: Category):
    """Return a single random review object from the specified category."""
    filtered = filter_reviews(lang, category)
    if not filtered:
        raise HTTPException(status_code=404, detail="No reviews found")
    return random.choice(filtered)


@app.get("/{lang}/{category}/random/{count}")
def get_multiple_random_reviews(lang: Language, category: Category, count: int):
    """Return a list of unique random reviews up to the requested count."""
    if count < 1:
        raise HTTPException(status_code=400, detail="Count must be at least 1")
    filtered = filter_reviews(lang, category)
    sample_size = min(count, len(filtered))
    return random.sample(filtered, sample_size)
