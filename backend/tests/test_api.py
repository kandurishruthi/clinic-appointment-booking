from datetime import datetime, timedelta, timezone

def register(client, email="patient@example.com"):
    return client.post("/auth/register", json={
        "name": "Test Patient", "email": email, "password": "StrongPass123"
    })

def token(client, email="patient@example.com"):
    response = client.post("/auth/login", json={"email": email, "password": "StrongPass123"})
    return response.json()["access_token"]

def test_register_login_and_auth_required(client):
    assert register(client).status_code == 201
    assert client.get("/slots").status_code == 401
    assert client.post("/auth/login", json={"email":"patient@example.com","password":"StrongPass123"}).status_code == 200

def test_patient_cannot_create_slot(client):
    register(client)
    headers = {"Authorization": f"Bearer {token(client)}"}
    start = datetime.now(timezone.utc) + timedelta(days=1)
    response = client.post("/slots", headers=headers, json={
        "starts_at": start.isoformat(), "ends_at": (start + timedelta(minutes=30)).isoformat()
    })
    assert response.status_code == 403

def test_duplicate_registration_rejected(client):
    assert register(client).status_code == 201
    assert register(client).status_code == 409
