import pytest
import io
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


@pytest.fixture
def auth_token():
    response = client.post(
        "/auth/signup",
        json={"email": "fileuser@example.com", "password": "testpass123"}
    )
    return response.json()["access_token"]


def test_upload_file(auth_token):
    file_content = b"Test file content"
    files = {"file": ("test.txt", io.BytesIO(file_content), "text/plain")}
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    response = client.post("/files/upload", files=files, headers=headers)
    assert response.status_code == 200
    assert response.json()["original_filename"] == "test.txt"


def test_list_files(auth_token):
    headers = {"Authorization": f"Bearer {auth_token}"}
    response = client.get("/files/", headers=headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_upload_with_compression(auth_token):
    file_content = b"Test file content for compression"
    files = {"file": ("test.txt", io.BytesIO(file_content), "text/plain")}
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    response = client.post("/files/upload?compress=true", files=files, headers=headers)
    assert response.status_code == 200
    assert response.json()["is_compressed"] == True


def test_unauthorized_access():
    response = client.get("/files/")
    assert response.status_code == 403
