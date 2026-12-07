"""Tests for category anime_count serialization and scoping."""

import pytest
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken

from core.models import Anime, Category


@pytest.fixture
def owner(db):
    return User.objects.create_user("owner", password="x")


@pytest.fixture
def stranger(db):
    return User.objects.create_user("stranger", password="x")


def auth_headers(user):
    token = RefreshToken.for_user(user).access_token
    return {"authorization": f"Bearer {token}"}


def test_list_categories_includes_per_category_anime_count(client, owner, stranger):
    watching = Category.objects.create(
        user=owner, name="Watching", order=0, user_category_id=1
    )
    empty = Category.objects.create(
        user=owner, name="Plan to Watch", order=1, user_category_id=2
    )
    other = Category.objects.create(
        user=stranger, name="Watching", order=0, user_category_id=1
    )
    Anime.objects.create(category=watching, name="Frieren", order=0)
    Anime.objects.create(category=watching, name="Naruto", order=1)
    Anime.objects.create(category=other, name="Bleach", order=0)

    resp = client.get("/api/v1/categories/", headers=auth_headers(owner))
    assert resp.status_code == 200
    data = resp.json()
    assert [(c["id"], c["name"], c["anime_count"]) for c in data] == [
        (watching.user_category_id, "Watching", 2),
        (empty.user_category_id, "Plan to Watch", 0),
    ]


def test_list_categories_preserves_explicit_order_with_counts(client, owner):
    first_created = Category.objects.create(
        user=owner, name="Last", order=2, user_category_id=1
    )
    second_created = Category.objects.create(
        user=owner, name="First", order=0, user_category_id=2
    )
    third_created = Category.objects.create(
        user=owner, name="Middle", order=1, user_category_id=3
    )
    Anime.objects.create(category=first_created, name="A", order=0)

    resp = client.get("/api/v1/categories/", headers=auth_headers(owner))
    assert resp.status_code == 200
    assert [c["id"] for c in resp.json()] == [
        second_created.user_category_id,
        third_created.user_category_id,
        first_created.user_category_id,
    ]


def test_create_category_returns_zero_anime_count(client, owner):
    resp = client.post(
        "/api/v1/categories/",
        {"name": "Favorites"},
        content_type="application/json",
        headers=auth_headers(owner),
    )
    assert resp.status_code == 201
    assert resp.json()["anime_count"] == 0


def test_retrieve_category_returns_anime_count(client, owner):
    cat = Category.objects.create(
        user=owner, name="Completed", order=0, user_category_id=1
    )
    Anime.objects.create(category=cat, name="Cowboy Bebop", order=0)

    resp = client.get("/api/v1/categories/1/", headers=auth_headers(owner))
    assert resp.status_code == 200
    assert resp.json()["anime_count"] == 1
