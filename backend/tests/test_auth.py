import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_signup():
    response = client.post(
        "/auth/signup",
        json={"email": "test@example.com", "password": "testpass123"}
    )
    assert response.status_code == 201
    assert "access_token" in response.json()
    assert response.json()["user"]["email"] == "test@example.com"


def test_signup_duplicate_email():
    client.post(
        "/auth/signup",
        json={"email": "duplicate@example.com", "password": "testpass123"}
    )
    response = client.post(
        "/auth/signup",
        json={"email": "duplicate@example.com", "password": "testpass123"}
    )
    assert response.status_code == 400


def test_login_success():
    client.post(
        "/auth/signup",
        json={"email": "login@example.com", "password": "testpass123"}
    )
    response = client.post(
        "/auth/login",
        json={"email": "login@example.com", "password": "testpass123"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_wrong_password():
    client.post(
        "/auth/signup",
        json={"email": "wrongpass@example.com", "password": "correctpass"}
    )
    response = client.post(
        "/auth/login",
        json={"email": "wrongpass@example.com", "password": "wrongpass"}
    )
    assert response.status_code == 401


def test_login_nonexistent_user():
    response = client.post(
        "/auth/login",
        json={"email": "nonexistent@example.com", "password": "anypass"}
    )
    assert response.status_code == 401
