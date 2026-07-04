"""Backend tests for Cristina PetCare reviews API."""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://furry-friends-care-20.preview.emergentagent.com").rstrip("/")
API = f"{BASE_URL}/api"

TEST_PREFIX = "qa_test_"


@pytest.fixture(scope="module")
def created_ids():
    ids = []
    yield ids
    # Cleanup via mongo (best-effort: rely on external cleanup by name prefix)


# ---------- GET /api/reviews ----------
def test_get_reviews_returns_200_and_list():
    r = requests.get(f"{API}/reviews", timeout=15)
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list)


# ---------- POST /api/reviews (valid) ----------
def test_post_review_valid_returns_200_and_persists(created_ids):
    payload = {
        "name": f"{TEST_PREFIX}Alice",
        "pet": "Con Rex, golden retriever",
        "rating": 5,
        "text": "Excelente cuidadora, muy atenta con mi perro durante toda la semana.",
    }
    r = requests.post(f"{API}/reviews", json=payload, timeout=15)
    assert r.status_code == 200, r.text
    body = r.json()
    assert "id" in body and isinstance(body["id"], str) and len(body["id"]) > 0
    assert body["name"] == payload["name"]
    assert body["pet"] == payload["pet"]
    assert body["rating"] == 5
    assert body["text"] == payload["text"]
    assert "created_at" in body
    created_ids.append(body["id"])

    # Verify persistence via GET
    r2 = requests.get(f"{API}/reviews", timeout=15)
    assert r2.status_code == 200
    ids = [x.get("id") for x in r2.json()]
    assert body["id"] in ids


def test_post_review_valid_without_pet(created_ids):
    payload = {
        "name": f"{TEST_PREFIX}Bob",
        "rating": 4,
        "text": "Muy profesional y cariñosa con mi gato durante la visita a casa.",
    }
    r = requests.post(f"{API}/reviews", json=payload, timeout=15)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["rating"] == 4
    assert body["pet"] is None or body["pet"] == ""
    created_ids.append(body["id"])


# ---------- POST /api/reviews (invalid) ----------
def test_post_review_rating_out_of_range():
    payload = {
        "name": f"{TEST_PREFIX}BadRating",
        "rating": 6,
        "text": "Este texto es suficientemente largo pero el rating es invalido.",
    }
    r = requests.post(f"{API}/reviews", json=payload, timeout=15)
    assert r.status_code == 422, f"expected 422 got {r.status_code}: {r.text}"


def test_post_review_rating_zero():
    payload = {
        "name": f"{TEST_PREFIX}ZeroRating",
        "rating": 0,
        "text": "Este texto es suficientemente largo pero el rating es cero.",
    }
    r = requests.post(f"{API}/reviews", json=payload, timeout=15)
    assert r.status_code == 422, r.text


def test_post_review_empty_name():
    payload = {
        "name": "",
        "rating": 5,
        "text": "Texto suficientemente largo para pasar la validacion de longitud.",
    }
    r = requests.post(f"{API}/reviews", json=payload, timeout=15)
    assert r.status_code == 422, r.text


def test_post_review_short_text():
    payload = {
        "name": f"{TEST_PREFIX}ShortText",
        "rating": 5,
        "text": "corto",  # < 10 chars
    }
    r = requests.post(f"{API}/reviews", json=payload, timeout=15)
    assert r.status_code == 422, r.text


def test_post_review_missing_fields():
    r = requests.post(f"{API}/reviews", json={"name": f"{TEST_PREFIX}Missing"}, timeout=15)
    assert r.status_code == 422


# ---------- Ordering: newest first ----------
def test_reviews_sorted_newest_first():
    payload = {
        "name": f"{TEST_PREFIX}Newest",
        "rating": 5,
        "text": "Esta es la reseña mas reciente para verificar el orden por fecha.",
    }
    r = requests.post(f"{API}/reviews", json=payload, timeout=15)
    assert r.status_code == 200
    new_id = r.json()["id"]

    r2 = requests.get(f"{API}/reviews", timeout=15)
    assert r2.status_code == 200
    reviews = r2.json()
    assert len(reviews) > 0
    # The just-created review must be at index 0 (sorted by created_at desc)
    assert reviews[0]["id"] == new_id, f"expected {new_id} at top, got {reviews[0].get('id')}"
