from uuid import uuid4

import pytest

from expense_api.tests.conftest import (
    auth_header,
    create_test_user,
    login_user,
)


async def _auth_with_category(client, email=None, category="food"):
    """Register + log in a user, create one category, return their auth headers."""
    kwargs = {"email": email} if email else {}
    await create_test_user(client, **kwargs)
    token = await login_user(client, **kwargs)
    headers = auth_header(token)

    r = await client.post(
        "/api/v1/categories/", json={"category_name": category}, headers=headers
    )
    assert r.status_code == 201, r.text
    return headers


async def _create_expense(client, headers, amount=100.0, category="food"):
    r = await client.post(
        "/api/v1/expenses/",
        json={"amount": amount, "category": category},
        headers=headers,
    )
    assert r.status_code == 201, r.text
    return r.json()

@pytest.mark.anyio
async def test_create_expense_without_token(client):
    await create_test_user(client)

    resp = await client.post(
        "/api/v1/expenses/", json={"amount": 120.2, "category": "food"}
    )
    assert resp.status_code == 401


@pytest.mark.anyio
async def test_create_without_category(client):
    await create_test_user(client)
    token = await login_user(client)

    resp = await client.post(
        "/api/v1/expenses/",
        json={
            "amount": 120.5,
            "category": "food",
        },
        headers=auth_header(token),
    )
    assert resp.status_code == 404, resp.text


@pytest.mark.anyio
async def test_create_category(client):
    await create_test_user(client)
    token = await login_user(client)

    await client.post(
        "/api/v1/categories/",
        json={"category_name": "food"},
        headers=auth_header(token),
    )

    resp = await client.post(
        "/api/v1/expenses/",
        json={"amount": 120.5, "category": "food"},
        headers=auth_header(token),
    )
    assert resp.status_code == 201, resp.text


@pytest.mark.anyio
async def test_invalid_expense(client):
    await create_test_user(client)
    token = await login_user(client)

    await client.post(
        "/api/v1/categories/",
        json={"category_name": "food"},
        headers=auth_header(token),
    )

    resp = await client.post(
        "/api/v1/expenses/",
        json={"amount": -1, "category": "food"},
        headers=auth_header(token),
    )
    assert resp.status_code == 422, resp.text


@pytest.mark.anyio
async def test_list_returns_only_own_expenses(client):
    # user A has one expense
    headers_a = await _auth_with_category(client, email="a@example.com")
    await _create_expense(client, headers_a, amount=50.0)

    # user B has none
    headers_b = await _auth_with_category(client, email="b@example.com")
    resp_b = await client.get("/api/v1/expenses/", headers=headers_b)
    assert resp_b.status_code == 200
    assert resp_b.json() == []

    # user A sees exactly their one
    resp_a = await client.get("/api/v1/expenses/", headers=headers_a)
    assert resp_a.status_code == 200
    assert len(resp_a.json()) == 1
    assert resp_a.json()[0]["amount"] == 50.0


@pytest.mark.anyio
async def test_get_expense_not_found(client):
    headers = await _auth_with_category(client)

    resp = await client.get(f"/api/v1/expenses/{uuid4()}", headers=headers)
    assert resp.status_code == 404, resp.text
    assert resp.json()["detail"] == "Expense not found"


@pytest.mark.anyio
async def test_cannot_get_another_users_expense(client):
    # user A creates an expense
    headers_a = await _auth_with_category(client, email="a@example.com")
    created = await _create_expense(client, headers_a)
    expense_id = created["expense_id"]

    # user B requests it by id -> 404, because queries are scoped to user_id
    headers_b = await _auth_with_category(client, email="b@example.com")
    resp = await client.get(f"/api/v1/expenses/{expense_id}", headers=headers_b)
    assert resp.status_code == 404, resp.text


@pytest.mark.anyio
async def test_get_expense_success(client):
    headers = await _auth_with_category(client)
    created = await _create_expense(client, headers, amount=75.0)

    resp = await client.get(f"/api/v1/expenses/{created['expense_id']}", headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["amount"] == 75.0
    assert resp.json()["category"] == "food"


@pytest.mark.anyio
async def test_delete_expense(client):
    headers = await _auth_with_category(client)
    created = await _create_expense(client, headers)
    expense_id = created["expense_id"]

    resp = await client.delete(f"/api/v1/expenses/{expense_id}", headers=headers)
    assert resp.status_code == 204, resp.text

    # it is really gone
    after = await client.get(f"/api/v1/expenses/{expense_id}", headers=headers)
    assert after.status_code == 404


@pytest.mark.anyio
async def test_delete_expense_not_found(client):
    headers = await _auth_with_category(client)

    resp = await client.delete(f"/api/v1/expenses/{uuid4()}", headers=headers)
    assert resp.status_code == 404, resp.text


@pytest.mark.anyio
async def test_update_expense(client):
    headers = await _auth_with_category(client)
    created = await _create_expense(client, headers, amount=100.0)
    expense_id = created["expense_id"]

    resp = await client.patch(
        f"/api/v1/expenses/{expense_id}",
        json={"amount": 250.0},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["amount"] == 250.0
    # category was left untouched
    assert resp.json()["category"] == "food"


@pytest.mark.anyio
async def test_update_expense_not_found(client):
    headers = await _auth_with_category(client)

    resp = await client.patch(
        f"/api/v1/expenses/{uuid4()}",
        json={"amount": 10.0},
        headers=headers,
    )
    assert resp.status_code == 404, resp.text


@pytest.mark.anyio
async def test_filter_expenses_by_category(client):
    headers = await _auth_with_category(client, category="food")
    # add a second category so we have two to filter between
    r = await client.post(
        "/api/v1/categories/", json={"category_name": "travel"}, headers=headers
    )
    assert r.status_code == 201, r.text

    await _create_expense(client, headers, amount=10.0, category="food")
    await _create_expense(client, headers, amount=20.0, category="travel")

    resp = await client.get("/api/v1/expenses/", params={"category": "food"}, headers=headers)
    assert resp.status_code == 200
    rows = resp.json()
    assert len(rows) == 1
    assert rows[0]["category"] == "food"


@pytest.mark.anyio
async def test_pagination_limit_bounds(client):
    headers = await _auth_with_category(client)

    too_small = await client.get("/api/v1/expenses/", params={"limit": 0}, headers=headers)
    assert too_small.status_code == 422  # limit has ge=1

    too_big = await client.get("/api/v1/expenses/", params={"limit": 101}, headers=headers)
    assert too_big.status_code == 422  # limit has le=100


@pytest.mark.anyio
async def test_pagination_offset_and_limit(client):
    headers = await _auth_with_category(client)
    for amount in (1.0, 2.0, 3.0, 4.0, 5.0):
        await _create_expense(client, headers, amount=amount)

    # skip 2, take 2 -> we should get 2 rows back
    resp = await client.get(
        "/api/v1/expenses/", params={"offset": 2, "limit": 2}, headers=headers
    )
    assert resp.status_code == 200
    assert len(resp.json()) == 2
