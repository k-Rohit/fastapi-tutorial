import pytest


@pytest.mark.anyio
async def test_register_user(client):
    resp = await client.post(
        "/api/v1/users/",
        json={"email":"alice@example.com","password":"pw123456"}
    )
    
    assert resp.status_code == 201, resp.text
    
    body = resp.json()
    assert body["email"] == "alice@example.com"
    assert "user_id" in body
    assert "password" not in body
    assert "hashed_password" not in body
    
@pytest.mark.anyio
async def test_register_missing_password(client):
    resp = await client.post(
        "/api/v1/users/",
        json={"email":"alice@example.com",}
    )
    assert resp.status_code == 422, resp.text


@pytest.mark.anyio
async def test_duplicate_emails(client):
    payload = {"email": "alice@example.com", "password": "pw1234567"}

    first = await client.post("/api/v1/users/", json=payload)
    assert first.status_code == 201, first.text          

    second = await client.post("/api/v1/users/", json=payload)
    assert second.status_code == 409, second.text        
    assert second.json()["detail"] == "Email already registered"

@pytest.mark.anyio
async def test_me_without_token(client):
    resp = await client.get("/api/v1/users/me")
    assert resp.status_code == 401, resp.text

@pytest.mark.anyio
async def test_login_wrong_password(client):
    resp = await client.post("/api/v1/users/",
                    json={"email":"alice@example.com","password":"pw123456"})
    assert resp.status_code == 201, resp.text
    
    resp = await client.post("/api/v1/auth/token",
                    data={"username":"alice@example.com","password":"pw1234"})
    assert resp.status_code == 401, resp.text
    