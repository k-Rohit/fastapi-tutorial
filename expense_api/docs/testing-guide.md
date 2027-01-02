# Testing FastAPI — a learning guide (for the Expense API)

This guide explains, in detail, the ideas from the testing video and maps them onto
**your** app (`expense_api`). It is a study document: read it top to bottom once, then
use the glossary and the "write your own" section as you add tests.

The video builds a **blog** app (posts, users, AWS S3 uploads, password-reset emails).
Your app is an **expense tracker** (users, auth, expenses, categories, reports, currency
conversion, admin roles). Wherever the video says "post", think "expense". Your app has
**no S3 and no email**, so those two sections are explained as *techniques* you'll reuse
later (e.g. for your `services/exchange.py`), not things to copy verbatim.

---

## 1. Why test at all?

You now have auth, async Postgres, roles, reports, currency conversion — lots of moving
parts. Every new feature can silently break an old one. Tests are code that exercises your
app and **fails loudly** when behaviour changes. They give you three things:

1. **Confidence** — you can refactor without fear; if you break something, a test goes red.
2. **Bug-catching** — they surface edge cases you didn't think about.
3. **A professional baseline** — on real teams, tests are expected, not optional.

The goal isn't 100% coverage. It's covering the **important paths and rules** of your app.

---

## 2. The big picture: what one test run actually does

```
pytest starts
  └─ (once) create all tables in a TEST database
       └─ for each test function:
            ├─ open a DB transaction
            ├─ give the test a logged-in HTTP client wired to the test DB
            ├─ run the test body  → make requests, assert on responses
            └─ ROLL BACK the transaction  (undo everything the test did)
  └─ (once) drop all tables
```

The key idea: **each test starts from an empty database and leaves no trace.** Tests never
touch your real/dev database, your real secrets, or the real internet.

---

## 3. Test dependencies, and the one async decision you must make

Install `pytest` as a **dev dependency** (only needed while developing, not in production):

```bash
uv add --dev pytest
```

You already have this in `pyproject.toml` under `[dependency-groups] dev`.

You do **not** need to install `httpx` separately: `fastapi[standard]` (installed in
tutorial 1) already pulls in **httpx**, which provides the `AsyncClient` we use to send
test requests. httpx also brings **anyio**, which has a built-in pytest plugin for running
async tests.

### The decision: how does pytest run `async def` tests?

Plain pytest only runs **synchronous** functions. Your app is async, so your tests will be
`async def`. Something has to run them on an event loop. There are **two** popular plugins,
and you must pick **exactly one** — mixing them causes confusing errors:

| Option | How you mark async tests | Extra install? | Notes |
|---|---|---|---|
| **anyio** (the video's choice) | `@pytest.mark.anyio` | none (comes with httpx) | Register with `pytest_plugins = ["anyio"]` |
| **pytest-asyncio** | nothing, if `asyncio_mode = "auto"` | `pytest-asyncio` | What you currently have installed |

> ⚠️ **The gotcha the video warns about:** if `pytest-asyncio` is installed **and** you set
> `asyncio_mode = "auto"`, it conflicts with anyio's built-in plugin. Use one world or the
> other.

**This guide follows the video → anyio.** To match it exactly you would:

1. Remove the unused plugin so nothing clashes: `uv remove --dev pytest-asyncio`
2. Register anyio and mark your async tests with `@pytest.mark.anyio` (shown below).

(If you'd rather keep `pytest-asyncio`, that's fine too — then you skip the `anyio_backend`
fixture and the `@pytest.mark.anyio` markers, and instead add
`[tool.pytest.ini_options] asyncio_mode = "auto"`. Just don't do both.)

---

## 4. Directory layout

```
tests/
├── __init__.py        # empty; helps pytest with imports
├── conftest.py        # shared fixtures + helpers (pytest finds this automatically)
├── test_users.py      # tests for the users/auth routes
├── test_expenses.py   # tests for the expenses routes
└── test_reports.py    # tests for the reports route
```

Rules pytest relies on:

- Files must be named `test_*.py`.
- Test functions must be named `test_*`.
- `conftest.py` is **special**: anything defined there is available to every test in that
  folder **without importing it**. It's where shared setup lives.

Your test files should **mirror your routers** (`routers/expenses.py` → `tests/test_expenses.py`).

---

## 4b. Which code goes in which file (build order)

Write the files **in this order** — each one depends on the one before, so you can run
`uv run pytest -v` as you go and catch problems early. Detailed code for the `conftest.py`
pieces is in §7; the test examples are in §8–§9. This section is the **map**.

> **Prerequisite (do this first):** create the test Postgres database your env override points
> at, exactly like `test_blog` in the video:
> ```bash
> createdb test_expenses -O blog_user      # or whatever your db user is
> ```

### Step 1 — `tests/__init__.py`
**Contents:** empty. Just create the file (helps pytest with imports). Nothing else.

### Step 2 — `tests/conftest.py`  (the machinery every test needs)
Build it top-to-bottom in this internal order. Each bullet links to the code in §7:

| Order | What to write | From |
|---|---|---|
| 1 | `os.environ["EXPENSE_DATABASE_URL"] = ...` and `EXPENSE_SECRET_KEY` — **before any app import** | §7a |
| 2 | the imports (httpx, sqlalchemy, `app`, `get_session`, models) | §7b |
| 3 | `pytest_plugins = ["anyio"]` + `anyio_backend` fixture | §7c |
| 4 | `test_engine` fixture (session-scoped) | §7d |
| 5 | `setup_database` fixture (create/drop tables) | §7e |
| 6 | `session` fixture (transactional rollback) | §7f |
| 7 | `client` fixture (dependency override + `ASGITransport`) | §7g |
| 8 | auth helpers: `create_test_user`, `login_user`, `auth_header` | §7h |

Write **all of §7** before moving on — no test can run without it.

### Step 3 — `tests/test_users.py`  (write this FIRST among test files)
Start with the **simplest possible test** (register → `201`) purely to prove the fixture chain
works. Then add the rest. Code in §8:

- `test_register_user` (the 422 example in §8)
- `test_duplicate_email_is_409` (§8)
- `test_me_requires_auth` — the 401 example (§8)
- login success / wrong-password → 401

👉 **Run `uv run pytest -v` now.** Green here = DB, session, and dependency override all work.

### Step 4 — `tests/test_expenses.py`
Core CRUD, building on the proven auth flow. Code in §8:
- `test_create_expense_success` (the 3-line auth setup, §8)
- create without token → 401
- `test_cannot_touch_another_users_expense` — ownership/403 (§8)
- invalid amount → 422

### Step 5 — `tests/test_categories.py`
Same shape as expenses. Add the duplicate-category case (your `UniqueConstraint`).

### Step 6 — `tests/test_reports.py`  (last — it needs everything above)
Richest file; covers your currency feature. Code in §8 and §9:
- empty report → zeros
- `test_report_converts_currency` — seeds expenses via the `session` fixture (§8)
- unknown currency → 400
- `test_report_uses_a_fake_rate` — the `convert_currency` mock (§9)

### The picture

```
tests/__init__.py        empty
tests/conftest.py        §7a → §7h   ← everything depends on this; write it fully first
tests/test_users.py      §8          ← simplest test first; RUN to validate the pipe
tests/test_expenses.py   §8
tests/test_categories.py §8
tests/test_reports.py    §8 + §9     ← most complex; write last
```

Two rules behind the order: **dependencies first** (conftest → users → features → reports),
and **prove the pipe early** (your first trivial test confirms the hard machinery before you
pile on more tests).

---

## 5. Glossary — the terms you asked about

Read this once; refer back as needed.

### `assert`
A plain Python statement. `assert X` does nothing if `X` is true, and raises
`AssertionError` if `X` is false. **pytest decides pass/fail purely by whether any assertion
raised.** You can add a message: `assert resp.status_code == 201, resp.text` — the message
(here, the response body) is printed when it fails, which makes debugging much faster.

### Fixture
A **reusable piece of setup** that a test receives by naming it as a parameter. You write a
function, decorate it with `@pytest.fixture`, and any test with a parameter of the same name
gets the fixture's value injected automatically. You never call it yourself.

```python
@pytest.fixture
def sample_amount():
    return 100.0

def test_it(sample_amount):   # pytest sees the name, runs the fixture, passes 100.0 in
    assert sample_amount == 100.0
```

A fixture can also **clean up** using `yield`: code **before** `yield` runs before the test,
the **yielded value** is what the test receives, and code **after** `yield` runs as teardown.

```python
@pytest.fixture
def thing():
    obj = make()      # setup
    yield obj         # <- test runs here, receives obj
    obj.close()       # teardown, always runs after the test
```

### Fixture injection / dependency injection
The mechanism above: you **declare what you need by name**, pytest **finds the matching
fixture** (first in the test file, then in `conftest.py`, then parent `conftest.py`s), runs
it (and anything *it* depends on, in the right order), and hands you the result. It's the
same idea as FastAPI's `Depends`.

### Scope
**How often a fixture is created and reused.** Set with `@pytest.fixture(scope=...)`:

| Scope | Created… |
|---|---|
| `function` (default) | once **per test** |
| `class` | once per test class |
| `module` | once per test file |
| `session` | once for the **entire** `pytest` run |

Why it matters: creating the DB **engine** and **tables** is expensive, so those are
`session`-scoped (done once). But the **per-test transaction** is `function`-scoped so every
test is isolated. There's also a subtle async rule: the event loop and the engine must share
a scope (both `session`), or you get "event loop is closed" errors (explained in §7).

### Marker (`@pytest.mark...`)
A label you attach to a test to change how pytest treats it. `@pytest.mark.anyio` tells the
anyio plugin "this is an async test, run it on an event loop." (Other markers you'll meet:
`@pytest.mark.skip`, `@pytest.mark.parametrize`.)

### `conftest.py`
A special pytest file for **shared fixtures and setup**. Auto-discovered; never imported.

### Dependency override (`app.dependency_overrides`)
A FastAPI dictionary that lets tests **swap out a `Depends(...)` function** for a fake one.
We use it to make every route that asks for `get_session` receive our **test** session
instead of the real Postgres one — without touching any route code. This is the single most
important testing feature FastAPI gives you.

### ASGI / `ASGITransport`
**ASGI** (Asynchronous Server Gateway Interface) is the standard protocol between an async
web server (like Uvicorn) and an async app (like FastAPI). `ASGITransport` lets httpx's
`AsyncClient` send requests **straight into your app object in memory** — no real server, no
network. It runs your real middleware and routes, so behaviour is realistic, but it's fast
and simple.

### `AsyncClient`
httpx's async HTTP client. Combined with `ASGITransport(app=app)`, `await client.get("/...")`
runs a full request through your app and returns the response.

### Transactional rollback pattern
The strategy for fast, isolated tests: create tables **once**; run **each test inside a DB
transaction**; **roll that transaction back** when the test ends so the DB is clean again;
drop tables **once** at the very end. Much faster than recreating tables per test, and you
never have to worry about delete order / foreign keys.

### Savepoint (`join_transaction_mode="create_savepoint"`)
A nested, inner transaction marker. Your app code calls `session.commit()` all the time. If
that were a *real* commit, we couldn't roll it back. This mode makes SQLAlchemy turn each
`commit()` into a **savepoint** instead of a real commit — the data looks committed to your
app, but the outer transaction never truly commits, so the final rollback wipes everything.
This is what makes "fake commits" possible.

### `NullPool`
Disables SQLAlchemy connection pooling in tests. Pooled connections can be reused across
tests and cause "connection already closed" / stale-connection errors with the per-test
transaction trick. `NullPool` → a fresh connection each time, no surprises.

### Mock / `monkeypatch` / `unittest.mock.patch`
**Mocking** = replacing a real thing (an external API call, an email send) with a fake during
a test, so you don't hit the real service. pytest has `monkeypatch` for simple swaps;
Python's built-in `unittest.mock` gives richer fakes (`AsyncMock` for async functions) that
**record how they were called**, so you can assert "this was awaited once with these args."

---

## 6. A quick detour: the *synchronous* test client (why we don't use it)

FastAPI ships a `TestClient` (from `fastapi.testclient`) that runs **synchronous** tests:

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient

demo = FastAPI()

@demo.get("/")
def home():
    return {"message": "hello"}

client = TestClient(demo)

def test_home():                       # note: regular def, not async
    resp = client.get("/")
    assert resp.status_code == 200
```

This is perfect for simple apps. **We don't use it for the Expense API** because our whole
stack is async (async engine, async sessions, async routes). Bridging a sync client to an
async DB setup is awkward, so we use httpx's `AsyncClient` + `ASGITransport` and keep
everything in the async world.

---

## 7. `conftest.py`, explained piece by piece (adapted to your app)

Below is the shared setup, written for `expense_api`. Build it top to bottom.

### 7a. Environment variables **before any app import** (critical)

Your `core/config.py` reads settings **at import time** from the `EXPENSE_`-prefixed
environment (and `.env`). If you import the app first, it loads your **real** dev database
URL and secret. So the very first thing in `conftest.py` — above every app import — is to
override those with test values:

```python
import os

# MUST come before importing anything from expense_api.
os.environ["EXPENSE_DATABASE_URL"] = (
    "postgresql+asyncpg://blog_user:password@localhost:5432/test_expenses"
)
os.environ["EXPENSE_SECRET_KEY"] = "test-secret-key-not-real"
```

> This is the single most common pydantic-settings gotcha: **import order matters.** Env
> overrides, *then* app imports.

(The video also sets fake AWS keys here. You have no AWS, so skip that — but if you later add
an external service, overriding its credentials here is the same idea.)

### 7b. The rest of the imports

```python
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from expense_api.db.models import Category, Expense, User  # noqa: F401 (registers tables)
from expense_api.db.session import get_session
from expense_api.main import app
```

### 7c. Register the anyio plugin and pick the backend

```python
pytest_plugins = ["anyio"]

@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"
```

`anyio` supports multiple async backends; this says "use asyncio." It's **session-scoped** so
there's **one event loop for the whole run** — which the engine below depends on.

### 7d. The test engine (session-scoped)

```python
@pytest.fixture(scope="session")
def test_engine():
    return create_async_engine(
        os.environ["EXPENSE_DATABASE_URL"],
        poolclass=NullPool,
    )
```

Same `create_async_engine` as `db/session.py`, but pointed at the **test** database and with
`NullPool`. Session-scoped so it's made once.

> **Why both this and `anyio_backend` must be session-scoped:** anyio creates one event loop
> per scope. If the backend were function-scoped, each test would get a new loop; the engine
> (made on the first test's loop) would then be bound to a loop that's already closed →
> "event loop is closed" errors. Matching both to `session` avoids that.

### 7e. Create tables once, drop them at the end

```python
@pytest.fixture(scope="session")
async def setup_database(test_engine, anyio_backend):
    async with test_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
    await test_engine.dispose()
```

`run_sync` bridges SQLAlchemy's **synchronous** `create_all`/`drop_all` into the async engine.
Everything between `yield` and the teardown is where the whole test session runs.

### 7f. The per-test session with rollback (the heart of it)

```python
@pytest.fixture
async def session(test_engine, setup_database):
    connection = await test_engine.connect()
    transaction = await connection.begin()

    test_session = AsyncSession(
        bind=connection,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",  # turn commits into savepoints
    )
    try:
        yield test_session
    finally:
        await test_session.close()
        await transaction.rollback()   # undo EVERYTHING this test did
        await connection.close()
```

Function-scoped (the default), so it runs per test. The `create_savepoint` mode is the "fake
commit" magic; the `rollback()` in `finally` is what guarantees no data leaks between tests.

### 7g. The client fixture (dependency override + ASGITransport)

```python
@pytest.fixture
async def client(session):
    async def override_get_session():
        yield session

    app.dependency_overrides[get_session] = override_get_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c

    app.dependency_overrides.clear()   # don't leak overrides into the next test
```

`dependency_overrides[get_session]` makes every route use the **test** session. `base_url`
is required by httpx but never hits the network. Clearing overrides afterward keeps tests
isolated.

> **Note:** `ASGITransport` does **not** run your app's `lifespan` (the `create_db_and_tables`
> on startup). That's fine here — tests build their own tables. If you ever had important
> startup code, you'd use `asgi-lifespan`'s `LifespanManager`.

### 7h. Authentication helpers

Many endpoints need a logged-in user, so make reusable helpers. **Your** auth routes differ
from the video: registration is `POST /api/v1/users/` and login is `POST /api/v1/auth/token`
(the video used `/api/v1/users/token`). Login uses **form data**, and your username field is
the **email**.

```python
DEFAULT_EMAIL = "test@example.com"
DEFAULT_PASSWORD = "test-password-123"

async def create_test_user(client, email=DEFAULT_EMAIL, password=DEFAULT_PASSWORD):
    resp = await client.post("/api/v1/users/", json={"email": email, "password": password})
    assert resp.status_code == 201, resp.text
    return resp.json()

async def login_user(client, email=DEFAULT_EMAIL, password=DEFAULT_PASSWORD):
    # OAuth2PasswordRequestForm expects FORM data (data=...), NOT json=...
    resp = await client.post(
        "/api/v1/auth/token",
        data={"username": email, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]

def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
```

> **Remember:** login = **form data** (`data=`), everything else = **JSON** (`json=`). Using
> JSON on the token endpoint is the classic first-time mistake and will fail.

---

## 8. Writing tests — the pattern and examples (adapted to your app)

Every test is **Arrange → Act → Assert**:

1. **Arrange** — set up state (ask for fixtures, create a user, seed expenses).
2. **Act** — make **one** HTTP call.
3. **Assert** — check status code and response body.

### Example: empty reports for a fresh user

```python
import pytest

@pytest.mark.anyio
async def test_report_is_empty_for_new_user(client):
    await create_test_user(client)
    token = await login_user(client)
    resp = await client.get("/api/v1/reports/", headers=auth_header(token))
    assert resp.status_code == 200
    body = resp.json()
    assert body["grand_total"] == 0
    assert body["by_category"] == []
```

### Example: 422 validation error (wrong *format*)

```python
@pytest.mark.anyio
async def test_register_missing_password_is_422(client):
    resp = await client.post("/api/v1/users/", json={"email": "x@example.com"})
    assert resp.status_code == 422
    assert "password" in resp.text   # pydantic names the missing field
```

### Example: 400 rule violation (valid format, breaks an app rule)

Note the distinction the video stresses: **422 = bad format**, **400/409 = valid data that
breaks a rule.** Your users route returns **409** for a duplicate email.

```python
@pytest.mark.anyio
async def test_duplicate_email_is_409(client):
    await create_test_user(client, email="dup@example.com")
    resp = await client.post(
        "/api/v1/users/",
        json={"email": "dup@example.com", "password": "another-pw"},
    )
    assert resp.status_code == 409
    assert resp.json()["detail"] == "Email already registered"
```

### Example: auth required (401)

```python
@pytest.mark.anyio
async def test_me_requires_auth(client):
    resp = await client.get("/api/v1/users/me")   # no token
    assert resp.status_code == 401
```

### Example: creating an expense when authenticated (the 3-line auth setup)

```python
@pytest.mark.anyio
async def test_create_expense_success(client):
    await create_test_user(client)                      # 1. make user
    token = await login_user(client)                    # 2. log in
    headers = auth_header(token)                         # 3. build header

    resp = await client.post(
        "/api/v1/expenses/",                             # adjust to your real route
        json={"amount": 100, "category": "food"},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["amount"] == 100
    assert body["category"] == "food"
```

### Example: ownership / 403 (two users)

This is the important authorization check — being logged in doesn't mean you can touch
someone else's data.

```python
@pytest.mark.anyio
async def test_cannot_touch_another_users_expense(client):
    # user one creates an expense
    await create_test_user(client, email="one@example.com")
    t1 = await login_user(client, email="one@example.com")
    created = await client.post(
        "/api/v1/expenses/", json={"amount": 50, "category": "food"},
        headers=auth_header(t1),
    )
    expense_id = created.json()["expense_id"]

    # user two tries to delete/update it
    await create_test_user(client, email="two@example.com")
    t2 = await login_user(client, email="two@example.com")
    resp = await client.delete(f"/api/v1/expenses/{expense_id}", headers=auth_header(t2))
    assert resp.status_code in (403, 404)   # match whatever your route returns
```

### Example: your currency feature (seed data directly)

Instead of creating data through the API, you can insert rows straight into the test DB via
the `session` fixture — faster and lets you set exact state. (Grouping is by current month,
so date the rows today.)

```python
from datetime import date
from uuid import UUID
from expense_api.db.models import Expense

@pytest.mark.anyio
async def test_report_converts_currency(client, session):
    user = await create_test_user(client)
    token = await login_user(client)

    session.add_all([
        Expense(user_id=UUID(user["user_id"]), category="food",
                amount=350.0, date_of_expense=date.today()),
    ])
    await session.commit()

    resp = await client.get(
        "/api/v1/reports/", params={"currency": "usd"}, headers=auth_header(token),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["currency"] == "USD"        # normalised to upper-case
    assert body["grand_total"] == 4.2       # 350 * 0.012, rounded
```

---

## 9. Mocking external services (technique for your `exchange.py` and future APIs)

The video mocks **AWS S3** and **email** so tests never hit real services. Your app has
neither yet — but it **does** have `services/exchange.py` (a mock currency API) and will
likely add real external calls later. The technique is the same, so here's the part that
transfers.

### Patch **where the name is used**, not where it's defined

The #1 mocking gotcha. When `routers/reports.py` does
`from expense_api.services.exchange import convert_currency`, it creates a **local name**
`convert_currency` *inside the reports module*. The route calls that local name. So you must
patch it **there**:

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.anyio
async def test_report_uses_a_fake_rate(client):
    user = await create_test_user(client)
    token = await login_user(client)

    # Patch the name AS LOOKED UP in the router, not in services.exchange.
    with patch(
        "expense_api.routers.reports.convert_currency",
        new=AsyncMock(return_value=2.0),     # AsyncMock because the real fn is async
    ) as fake:
        resp = await client.get("/api/v1/reports/", headers=auth_header(token))

    assert resp.status_code == 200
    fake.assert_awaited_once()               # verify it was actually awaited
```

- `AsyncMock` (not `Mock`) because `convert_currency` is `async`.
- Mocks **record calls**, so `assert_awaited_once()` / `assert_awaited_once_with(...)` let you
  check *how* it was used, not just the response.
- If you later add S3 (`boto3` + `moto`'s `mock_aws`) or email (`aiosmtplib`), the same
  "replace the external call with a fake, assert on the fake" approach applies.

---

## 10. Running pytest

```bash
uv run pytest                                   # run everything in tests/
uv run pytest -v                                # verbose: one line per test
uv run pytest tests/test_reports.py             # just one file
uv run pytest tests/test_reports.py::test_report_converts_currency   # one test
uv run pytest -k currency                        # every test whose name matches "currency"
uv run pytest -s                                 # show print() output (for debugging)
```

- No `-v` → a compact row of dots (one per passing test) and a summary.
- A failing `assert` prints the file, the test, and the compared values.

---

## 11. Two gotchas worth re-reading

1. **Import order in `conftest.py`:** set the `EXPENSE_` env vars **before** importing
   anything from `expense_api`, or you'll load real settings. (§7a)
2. **Patch where used, not where defined:** patch `routers.reports.convert_currency`, not
   `services.exchange.convert_currency`. (§9)

---

## 12. Your turn — tests to implement in the Expense API

Use the patterns above. Suggested order (easy → harder):

- [ ] `test_users.py`: register success; register missing field → 422; duplicate email → 409;
      `GET /me` without token → 401; `GET /me` with token returns the right email; wrong
      password on login → 401.
- [ ] `test_expenses.py`: create expense (authed) → 201; create without token → 401; list
      returns only the current user's expenses; update/delete someone else's → 403/404;
      invalid amount (e.g. negative) → 422.
- [ ] `test_categories.py`: create category; duplicate category for same user is rejected
      (you have a `UniqueConstraint("user_id", "name")`).
- [ ] `test_reports.py`: empty report → zeros; totals + per-category grouping; currency
      conversion (`?currency=usd`); unknown currency → 400; report excludes other users'
      expenses; the `convert_currency` mock example in §9.
- [ ] `test_admin.py`: a normal user hitting an admin route → 403; an admin user → 200.
      (You'll need a helper that creates a user and sets `role="admin"` directly via the
      `session` fixture, since there's no API to self-promote.)

### A good use of AI here
Once you've written a batch, ask: *"Here's my expense API and my tests — what cases or edge
cases am I not covering?"* That's one of the better uses of AI for testing: finding the gaps
you didn't think of.

---

## 13. How this maps to what the video covered

| Video (blog app) | Your app (expense API) |
|---|---|
| posts | expenses |
| `POST /api/v1/users/token` login | `POST /api/v1/auth/token` login |
| AWS S3 upload + `moto` mock | *(none yet)* — technique reused for `services/exchange.py` |
| password-reset email + `AsyncMock` | *(none yet)* — same mocking technique in §9 |
| `get_db` dependency | `get_session` dependency |
| `Base.metadata` (SQLAlchemy) | `SQLModel.metadata` |
| separate `test_blog` Postgres DB | separate `test_expenses` Postgres DB |

Everything else — fixtures, scope, transactional rollback, savepoints, `ASGITransport`,
dependency overrides, auth helpers, the 401/403/422/409 distinctions — applies unchanged.
