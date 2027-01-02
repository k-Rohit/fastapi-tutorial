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
    