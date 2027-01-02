import pytest

from expense_api.tests.conftest import (
    auth_header,
    create_test_user,
    login_user,
)


@pytest.mark.anyio
async def test_create_category_success(client):
    await create_test_user(client)
    token = await login_user(client)

    resp = await client.post(
        "/api/v1/categories/",
        json={"category_name": "food"},
        headers=auth_header(token),
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["name"] == "food"


@pytest.mark.anyio
async def test_create_category_requires_auth(client):
    resp = await client.post(
        "/api/v1/categories/",
        json={"category_name": "food"},
    )
    assert resp.status_code == 401, resp.text


@pytest.mark.anyio
async def test_duplicate_category_same_user_is_409(client):
    await create_test_user(client)
    headers = auth_header(await login_user(client))

    first = await client.post(
        "/api/v1/categories/", json={"category_name": "food"}, headers=headers
    )
    assert first.status_code == 201, first.text

    second = await client.post(
        "/api/v1/categories/", json={"category_name": "food"}, headers=headers
    )
    assert second.status_code == 409, second.text
    assert second.json()["detail"] == "This Category already exists!"


@pytest.mark.anyio
async def test_same_category_name_for_different_users_is_allowed(client):
    # user A creates "food"
    await create_test_user(client, email="a@example.com")
    token_a = await login_user(client, email="a@example.com")
    ra = await client.post(
        "/api/v1/categories/", json={"category_name": "food"}, headers=auth_header(token_a)
    )
    assert ra.status_code == 201, ra.text

    # user B creates "food" too -> allowed (unique is per-user)
    await create_test_user(client, email="b@example.com")
    token_b = await login_user(client, email="b@example.com")
    rb = await client.post(
        "/api/v1/categories/", json={"category_name": "food"}, headers=auth_header(token_b)
    )
    assert rb.status_code == 201, rb.text


@pytest.mark.anyio
async def test_empty_category_name_is_422(client):
    await create_test_user(client)
    token = await login_user(client)

    resp = await client.post(
        "/api/v1/categories/",
        json={"category_name": ""},
        headers=auth_header(token),
    )
    assert resp.status_code == 422, resp.text


@pytest.mark.anyio
async def test_list_returns_only_own_categories(client):
    # user A creates two categories
    await create_test_user(client, email="a@example.com")
    token_a = await login_user(client, email="a@example.com")
    for name in ("food", "travel"):
        r = await client.post(
            "/api/v1/categories/", json={"category_name": name}, headers=auth_header(token_a)
        )
        assert r.status_code == 201, r.text

    # user B has none of their own
    await create_test_user(client, email="b@example.com")
    token_b = await login_user(client, email="b@example.com")
    resp_b = await client.get("/api/v1/categories/", headers=auth_header(token_b))
    assert resp_b.status_code == 200
    assert resp_b.json() == []

    # user A sees exactly their two
    resp_a = await client.get("/api/v1/categories/", headers=auth_header(token_a))
    assert resp_a.status_code == 200
    names = {c["name"] for c in resp_a.json()}
    assert names == {"food", "travel"}
