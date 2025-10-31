import pytest
import io
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def auth_and_file():
    signup_response = client.post(
        "/auth/signup",
        json={"email": "lockuser@example.com", "password": "testpass123"}
    )
    token = signup_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    file_content = b"Test file for locking"
    files = {"file": ("locktest.txt", io.BytesIO(file_content), "text/plain")}
    upload_response = client.post("/files/upload", files=files, headers=headers)
    file_id = upload_response.json()["id"]
    
    return {"token": token, "file_id": file_id, "headers": headers}


def test_acquire_lock(auth_and_file):
    response = client.post(
        "/locks/acquire",
        json={"file_id": auth_and_file["file_id"]},
        headers=auth_and_file["headers"]
    )
    assert response.status_code == 200
    assert response.json()["file_id"] == auth_and_file["file_id"]


def test_release_lock(auth_and_file):
    client.post(
        "/locks/acquire",
        json={"file_id": auth_and_file["file_id"]},
        headers=auth_and_file["headers"]
    )
    
    response = client.post(
        "/locks/release",
        json={"file_id": auth_and_file["file_id"]},
        headers=auth_and_file["headers"]
    )
    assert response.status_code == 200


def test_lock_conflict(auth_and_file):
    client.post(
        "/locks/acquire",
        json={"file_id": auth_and_file["file_id"]},
        headers=auth_and_file["headers"]
    )
    
    other_signup = client.post(
        "/auth/signup",
        json={"email": "otheruser@example.com", "password": "testpass123"}
    )
    other_token = other_signup.json()["access_token"]
    other_headers = {"Authorization": f"Bearer {other_token}"}
    
    response = client.post(
        "/locks/acquire",
        json={"file_id": auth_and_file["file_id"]},
        headers=other_headers
    )
    assert response.status_code == 423
