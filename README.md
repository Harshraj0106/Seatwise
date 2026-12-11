# Seatwise

A full-stack event ticket booking system, built test-first for the Incubyte TDD kata.

**Live demo: [seatwise-three.vercel.app](https://seatwise-three.vercel.app)**. Register an account to browse and book. The API runs at [seatwise-api-hazel.vercel.app](https://seatwise-api-hazel.vercel.app/api/health), with demo data in a Supabase PostgreSQL database.

People browse upcoming concerts, conferences, matches and plays, filter them, book tickets and cancel bookings. Admins create, edit and delete events and add seats. The backend is a FastAPI service with a layered design and a test for every business rule. The frontend is a React single-page app designed around one idea: every event is a printed ticket.

![The events dashboard](docs/screenshots/02-events.png)

**Contents:** [Features](#features) · [Tech stack](#tech-stack) · [Architecture](#architecture) · [Run it locally](#run-it-locally) · [Environment variables](#environment-variables) · [Tests](#tests) · [API](#api) · [Design decisions](#design-decisions) · [Screenshots](#screenshots) · [Test report](#test-report) · [Deployment](#deployment) · [My AI usage](#my-ai-usage)

---

## Features

**Everyone who is logged in can:**

- See all upcoming events, soonest first, with the next one featured.
- Search and filter by name, venue or city, category, date range and price range, in any combination.
- Book tickets with a quantity picker that can't go past the seats left. Book is disabled, with the reason shown, when an event is sold out or has already started.
- See their own bookings, newest first, and cancel any that are still cancellable after a confirmation step.

**Admins can also:**

- Create, edit and delete events.
- Add seats to an event.

**Behind the scenes:**

- Event codes are unique, enforced by the database and reported as a readable 409.
- Ticket prices are snapshotted at booking time, so changing an event's price never changes old bookings.
- Seat counts can't be oversold, even under simultaneous requests. This is proven by a race test on PostgreSQL.
- Cancelling sets the booking to cancelled and returns its seats in one transaction.
- Deleting an event cancels its confirmed bookings and keeps them in each user's history.
- Every error response has the same JSON shape.

## Tech stack

| Part | Choices |
| --- | --- |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2, PyJWT, bcrypt |
| Database | PostgreSQL in production; a SQLite file for local development and tests |
| Backend tests | pytest, pytest-cov, FastAPI's TestClient |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS v4, React Router, TanStack Query |
| Frontend tests | Vitest, React Testing Library, user-event, MSW (Mock Service Worker) |

## Architecture

```mermaid
flowchart LR
    subgraph Browser["React app (frontend/)"]
        P[Pages] --> H[Query hooks]
        H --> C[API client]
    end
    C -- "JSON over HTTPS + Bearer token" --> R
    subgraph API["FastAPI (backend/)"]
        R[Routers<br/>HTTP only] --> S[Services<br/>business rules]
        S --> Repo[Repositories<br/>queries only]
    end
    Repo --> DB[(PostgreSQL<br/>or SQLite)]
```

The backend has three layers, each with one job:

- **Routers** turn HTTP into function calls: parse the body, pick the dependencies (database session, current user, current time), return a schema. They contain no rules.
- **Services** hold every business rule and own the transaction: they decide when to commit or roll back.
- **Repositories** only add rows and run queries. They flush but never commit.

Two dependencies are injected so tests can control them. Each test gets **its own database file**, and a **clock** that tests can move forward to make an event "already started".

**How overselling is prevented.** Booking runs a single conditional `UPDATE`:

```sql
UPDATE events
SET    seats_available = seats_available - :tickets
WHERE  id = :id AND deleted_at IS NULL AND starts_at > :now AND seats_available >= :tickets
RETURNING price_minor;
```

Checking the seats and taking them is one statement, so there is no gap between reading the count and writing it. In PostgreSQL a second booking for the same event waits on the row lock. Once the first commits, the second re-checks `seats_available >= :tickets` against the new value. If no row comes back, the service reads the event only to explain why: not found, already started, or not enough seats. `RETURNING` also gives the price at that same moment, which becomes the booking's price snapshot.

Cancelling works the same way. It flips the status only `WHERE status = 'confirmed'`, so two parallel cancels can't both return the seats. Adding seats is an in-place increment, so it can't overwrite a concurrent booking. A `CHECK (seats_available >= 0)` constraint is the last line of defence.

```
.
├── backend/
│   ├── app/
│   │   ├── main.py          app factory: settings, engine and clock are injectable
│   │   ├── config.py        settings from environment variables
│   │   ├── db.py            engine, Base, Money (paise) and UTCDateTime column types
│   │   ├── errors.py        AppError types and the one {detail, code} error shape
│   │   ├── security.py      bcrypt and JWT
│   │   ├── deps.py          database session, settings, clock, current user, admin guard
│   │   ├── models/          User, Event, Booking
│   │   ├── schemas/         request and response models (Pydantic)
│   │   ├── routers/         auth, events, bookings
│   │   ├── services/        auth, events, bookings: the business rules
│   │   ├── repos/           users, events, bookings: the queries
│   │   └── cli.py           create-admin and seed commands
│   ├── alembic/             migrations 0001 to 0004
│   └── tests/               one file per feature, plus Postgres race tests
├── frontend/
│   └── src/
│       ├── api/             fetch client, types, TanStack Query hooks
│       ├── auth/            session storage, AuthProvider, route guards
│       ├── components/      TicketCard, BookDialog, FilterPanel, Dialog, Field, Toast…
│       ├── pages/           Login, Register, Events, MyBookings, Admin, EventForm
│       └── test/            MSW server, fixtures, renderApp helper
├── docs/                    screenshots and test reports
├── prompts/                 exported AI chat history
└── docker-compose.yml       optional local PostgreSQL
```

## Run it locally

You need **Python 3.12**, **Node 22.12 or newer** and **git**. Docker is optional; you only need it to run the PostgreSQL race tests.

### 1. Backend

```bash
git clone https://github.com/Harshraj0106/Seatwise.git
cd Seatwise/backend

python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp .env.example .env               # Windows: copy .env.example .env
```

Open `backend/.env` and set `JWT_SECRET` to a random value of at least 32 characters. The app refuses to start without one. This command prints a suitable value:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Then create the database, add demo data and an admin account, and start the API:

```bash
alembic upgrade head                                            # creates dev.db (SQLite)
python -m app.cli seed                                          # 12 demo events
python -m app.cli create-admin --email admin@example.com --name "Admin"   # asks for a password
uvicorn app.main:create_app --factory --reload --port 8000
```

The API is now on http://localhost:8000, with interactive docs at http://localhost:8000/docs.

### 2. Frontend

In a second terminal:

```bash
cd Seatwise/frontend
npm ci
npm run dev
```

Open http://localhost:5173. The Vite dev server forwards `/api` to the backend on port 8000, so no CORS setup is needed locally. Register a normal account to book tickets, or log in with the admin account you created to manage events.

### Admin accounts

Registering always creates a regular user: the register endpoint rejects a `role` field. Admins come only from the command line:

```bash
python -m app.cli create-admin --email someone@example.com --name "Their Name"
```

- **New email:** this creates an admin. The password is read from the `ADMIN_PASSWORD` environment variable, or asked for at a hidden prompt. It's never taken as a command-line flag, because flags end up in shell history.
- **Existing email:** this promotes that account to admin and leaves its password alone.

`python -m app.cli seed` adds the demo events and is safe to run more than once.

### Using PostgreSQL locally (optional)

```bash
docker compose up -d db
```

Then set `DATABASE_URL=postgresql+psycopg://tickets:tickets@localhost:5432/tickets` in `backend/.env` and run `alembic upgrade head` again.

## Environment variables

**Backend** (`backend/.env`, see `backend/.env.example`)

| Variable | Required | Default | What it does |
| --- | --- | --- | --- |
| `JWT_SECRET` | yes | none | Signs login tokens. At least 32 characters; the app won't start otherwise. |
| `DATABASE_URL` | no | `sqlite:///./dev.db` | Database connection. `postgres://` and `postgresql://` URLs from hosts like Neon or Render are accepted as they are. |
| `CORS_ORIGINS` | no | `http://localhost:5173` | Comma-separated list of sites allowed to call the API. |
| `JWT_TTL_MINUTES` | no | `60` | How long a login lasts. |
| `BCRYPT_ROUNDS` | no | `12` | Password hashing cost. |
| `ADMIN_PASSWORD` | no | none | Read by `create-admin` instead of prompting. |

**Frontend** (`frontend/.env`, see `frontend/.env.example`)

| Variable | Required | What it does |
| --- | --- | --- |
| `VITE_API_URL` | only when deployed | Base URL of the API, for example `https://seatwise-api.onrender.com`. Leave it empty locally. |

## Tests

```bash
# Backend: from backend/, with the virtualenv active
pytest                                   # 155 tests, about 7 seconds; 3 Postgres-only tests skip
pytest --cov --cov-report=term-missing   # with coverage

# Race tests on a real PostgreSQL. They drop and recreate tables, so use a throwaway database:
docker compose up -d db
docker compose exec db createdb -U tickets tickets_test
TEST_DATABASE_URL=postgresql+psycopg://tickets:tickets@localhost:5432/tickets_test pytest -m postgres

# Frontend: from frontend/
npm test                                 # 36 tests
npm run coverage
npm run typecheck
```

**What the backend tests cover:**

- Every business rule, through the HTTP API.
- The database constraints, tested directly.
- The custom column types.
- A check that the Alembic migrations build exactly the schema the models describe.
- Race tests that release 20 threads at the same instant against PostgreSQL.

To show the race tests can actually fail, I temporarily swapped in a naive read-then-write booking. It let all 20 buyers book 5 seats. With the conditional `UPDATE`, exactly 5 succeed.

The frontend tests render the whole app at a URL, and MSW stands in for the API. Requests nobody planned for fail the test.

**Where each rule is tested**

| Rule | Tests |
| --- | --- |
| Register, login, JWT, 401 for missing, expired, forged (`alg: none`) and orphaned tokens | `test_register.py`, `test_login.py`, `test_me.py` |
| Users can't make themselves admin; admins come from the CLI; non-admins get 403 | `test_register.py`, `test_cli.py`, `test_roles.py` |
| Event fields, UTC times, Decimal prices, strict seat counts | `test_events_create.py`, `test_db_types.py` |
| Unique event code: database constraint, 409 on create and update, keeping your own code | `test_events_create.py`, `test_events_update.py` |
| Upcoming list, search filters, inclusive ranges, 422 when min > max | `test_events_read.py`, `test_events_search.py` |
| Tickets: whole number ≥ 1 and ≤ seats left; every rejection leaves seats unchanged | `test_booking.py` |
| No booking once an event has started (including exactly at the start time) | `test_booking.py` |
| Price snapshot: a later price change doesn't alter old bookings; exact totals | `test_my_bookings.py` |
| Add seats: admin only, positive whole number | `test_add_seats.py` |
| Cancel: owner only, before the start, only once, all-or-nothing | `test_cancel.py` |
| Deleting an event with bookings | `test_events_delete.py` |
| No overselling under concurrency | `test_concurrency.py` (PostgreSQL) |
| One error shape for 404, 405, 422 and 500 | `test_errors.py`, plus every test that checks `code` |
| Frontend: login form, Book disabled states, Cancel visibility, admin-only UI | `LoginPage.test.tsx`, `EventsPage.test.tsx`, `MyBookingsPage.test.tsx`, `routes.test.tsx`, `AdminPage.test.tsx` |

## API

Every endpoint except register, login and health needs an `Authorization: Bearer <token>` header. The interactive docs are at `/docs` while the backend runs.

| Method | Path | Who | Success | Errors |
| --- | --- | --- | --- | --- |
| POST | `/api/auth/register` | anyone | 201 token and user | 409 `EMAIL_TAKEN`, 422 |
| POST | `/api/auth/login` | anyone | 200 token and user | 401 `INVALID_CREDENTIALS` |
| GET | `/api/auth/me` | user | 200 user | 401 |
| GET | `/api/events` | user | 200 upcoming events | 401 |
| GET | `/api/events/search` | user | 200 matching events | 422 |
| GET | `/api/events/{id}` | user | 200 event | 404 `EVENT_NOT_FOUND` |
| POST | `/api/events` | admin | 201 event | 403, 409 `EVENT_CODE_TAKEN`, 422 |
| PUT | `/api/events/{id}` | admin | 200 event | 403, 404, 409, 422 |
| DELETE | `/api/events/{id}` | admin | 204 | 403, 404 |
| POST | `/api/events/{id}/book` | user | 201 booking | 404, 409 `NOT_ENOUGH_SEATS` or `EVENT_STARTED`, 422 |
| POST | `/api/events/{id}/add-seats` | admin | 200 event | 403, 404, 409 `EVENT_STARTED`, 422 |
| GET | `/api/bookings/me` | user | 200 bookings | 401 |
| POST | `/api/bookings/{id}/cancel` | the booking's owner | 200 booking | 403 `NOT_BOOKING_OWNER`, 404, 409 `ALREADY_CANCELLED` or `EVENT_STARTED` |
| GET | `/api/health` | anyone | 200 | none |

The search query parameters are `q` (name), `venue`, `category`, `date_from`, `date_to`, `min_price` and `max_price`. They can be combined. Dates must include a timezone, for example `2026-12-20T00:00:00+05:30`.

**Example bodies**

```jsonc
// POST /api/events
{ "code": "NH7-PUNE", "name": "NH7 Weekender", "venue": "Mahalaxmi Lawns, Pune",
  "category": "concert", "starts_at": "2027-03-01T19:00:00+05:30",
  "price": "1499.00", "seats_available": 500 }

// POST /api/events/7/book
{ "tickets": 2 }

// The booking that comes back
{ "id": 12, "event": { "id": 7, "code": "NH7-PUNE", "name": "NH7 Weekender", "venue": "...",
  "category": "concert", "starts_at": "2027-03-01T13:30:00Z" },
  "tickets": 2, "unit_price": "1499.00", "total_price": "2998.00", "status": "confirmed",
  "booked_at": "2026-12-11T06:10:00Z", "cancelled_at": null, "can_cancel": true }
```

**Error shape.** Every error, including unknown routes and server crashes, looks like this:

```json
{ "detail": "Only 3 seats left", "code": "NOT_ENOUGH_SEATS" }
```

Validation errors (422) also list the fields, so the frontend can show each message next to its input:

```json
{ "detail": "Validation failed", "code": "VALIDATION_ERROR",
  "errors": [{ "field": "tickets", "message": "Input should be greater than or equal to 1" }] }
```

Status codes follow one rule. 422 means the input itself is wrong. 409 means the input is fine but clashes with the current state: a taken code, not enough seats, the event has started, or the booking is already cancelled.

## Design decisions

Where the spec left room, I listed the options, chose one, and recorded it here. D1 to D10 were agreed before any code was written. The rest came up while building.

| # | Question | Decision | Why |
| --- | --- | --- | --- |
| D1 | What happens when an admin deletes an event that has bookings? | **Soft delete.** The event gets a `deleted_at` time and disappears from every endpoint. Its confirmed bookings are cancelled in the same transaction and stay in users' history. Its code stays reserved. | Blocking the delete (409) would leave admins unable to remove a cancelled show. A hard delete would destroy booking records, and the spec says every booking is stored. |
| D2 | Cancelling someone else's booking | **403** `NOT_BOOKING_OWNER`, even for admins. | Matches the spec's wording: "only the user who made it". The alternative, 404, would hide that the booking exists. |
| D3 | Can `PUT /api/events/{id}` change `seats_available`? | **No**; sending it is a 422. Seats change only through add-seats and bookings. | An admin form loaded a minute ago holds a stale seat count. Saving it would silently undo bookings made since. |
| D4 | Currency | Indian rupees only, shown with Indian digit grouping (₹1,00,000). | One market; no currency field needed. |
| D5 | Does search include past events? | No, it covers upcoming events only, like the dashboard. | Past events can't be booked, so finding them helps nobody. |
| D6 | Does register log you in? | Yes, it returns a token, the same as login. | One less step after signing up. |
| D7 | Pagination | None; lists are sorted and returned in full. | The kata's data is small. It's a known limit: add `limit`/`offset` before thousands of events. |
| D8 | Creating events in the past, free events, zero seats | Creating an event in the past is rejected. A price of 0 (free) and 0 seats are allowed. On update, the start time must be in the future only if it's being changed. | An admin can still fix a typo on an event that has already started. |
| D9 | Where the frontend keeps the token | `localStorage`. | Simple, and it survives reloads. The trade-off is that a script injected by an XSS bug could read it. An httpOnly cookie avoids that but needs CSRF protection; that's the next step for production. |
| D10 | Adding seats to an event that has started | 409 `EVENT_STARTED`. | Those seats could never be sold. |
| | Money | Stored as **integer paise** with a custom `Money` column type, and sent in JSON as a 2-decimal string (`"1499.00"`). | SQLite has no exact decimal type (it would store a float). Integer paise are exact on both databases. A string stops JavaScript clients turning prices into floats. Totals are computed in `Decimal`. |
| | Time | Every datetime must include a timezone, is stored in UTC, and is shown in the viewer's own timezone. An event starting exactly now counts as started. | No guessing about what "7:30 pm" meant. |
| | Unknown request fields | Rejected with 422. | It's what makes `"role": "admin"` on register fail loudly instead of being silently ignored. |
| | Roles | Read from the database on every request, never trusted from the token. | Demoting or deleting a user takes effect immediately. |
| | Login failures | The same 401 for an unknown email and a wrong password. An unknown email still runs one bcrypt check. | Neither the message nor the response time reveals who has an account. |
| | Weak JWT secret | The app refuses to start with a secret under 32 characters. | That's the RFC 7518 minimum for HS256. |
| | Upper bounds | At most 100,000 tickets per booking and seats per add-seats request. | Stops absurd values overflowing the database's integer and crashing the request. |
| | Event codes | Trimmed, uppercased, 3 to 20 letters, digits or dashes. | `nh7-pune` and `NH7-PUNE` are the same code. |
| | Search text | `%` and `_` are matched literally. | Searching "100%" shouldn't match everything. |
| | Fonts | Bundled with the app (`@fontsource`) instead of loaded from Google Fonts. | No third-party request, faster first paint, works offline. |
| | AI co-author line in commits | `Co-authored-by: Claude <claude@noreply.invalid>` | The spec's example address, `AI@users.noreply.github.com`, belongs to a real GitHub user named `ai`, who then showed up as a contributor to this repo. I rewrote that one line in each existing commit and force-pushed once. Authors, dates, code and messages are otherwise byte-identical; this was verified before pushing. A `.invalid` address can never belong to anyone, and the AI co-authorship is still disclosed on every commit. |
| | Known warning | The backend test run prints one `StarletteDeprecationWarning` about `httpx`. | The stack specifies httpx with FastAPI's TestClient, and it works. The warning comes from the library, not this code. |

## Screenshots

These are from the app running against the real backend with the seed data, at desktop (1280px) and phone (390px) widths.

| | |
| --- | --- |
| ![Login](docs/screenshots/01-login.png) Log in: the form is the ticket body, the brand is the stub | ![Events on a phone](docs/screenshots/03-events-mobile.png) Events on a phone: the stub moves below the ticket |
| ![Booking dialog](docs/screenshots/04-book-dialog.png) Booking: picker capped at seats left, running total | ![Booked](docs/screenshots/05-booked.png) Booked: the stub tears off, and a notification confirms it |
| ![My bookings](docs/screenshots/06-my-bookings.png) My bookings: Cancel only where allowed; cancelled ones struck through | ![Admin](docs/screenshots/07-admin.png) Admin: edit, add seats and delete; "Sold out" in red |
| ![Event form](docs/screenshots/08-event-form-mobile.png) New event form with inline validation | ![Booking on a phone](docs/screenshots/09-book-mobile.png) The booking dialog is a bottom sheet on phones |

The events dashboard is at the top of this README.

## Test report

The full output, including coverage per file, is saved in [`docs/test-report/backend.txt`](docs/test-report/backend.txt) and [`docs/test-report/frontend.txt`](docs/test-report/frontend.txt).

| Suite | Tests | Coverage |
| --- | --- | --- |
| Backend (pytest, SQLite plus the PostgreSQL race tests) | **158 passed** | **99%** of lines and branches in `app/` |
| Frontend (Vitest + React Testing Library) | **36 passed** | **90%** of lines in `src/` |

The few uncovered backend lines are the CLI's `if __name__ == "__main__"`, the real-clock default, and one null-value branch in the Money type. Coverage was never the goal; each test pins down a rule or a bug that actually came up.

**Commit history.** The history follows red, green, refactor. Each `test:` commit was made with its new tests failing, and the failing output is shown in the chat log in `prompts/`. A few of those commits also include guard tests that already passed, for example "unknown origins get no CORS header"; the chat points these out. Then a `feat:` commit makes the new tests pass, and `refactor:` commits clean up with the suite still green. Two commits are not red steps, and say so in their messages:

- The race tests, which verify code that already existed. They were first shown failing against a deliberately naive booking.
- A `fix:` commit for three visual bugs that only a screenshot review could find.

## Deployment

The live demo runs entirely on free tiers:

| Part | Where | Address |
| --- | --- | --- |
| Frontend | Vercel project `seatwise`, root directory `frontend` | https://seatwise-three.vercel.app |
| API | Vercel project `seatwise-api`, root directory `backend`, functions in Mumbai (`bom1`) | https://seatwise-api-hazel.vercel.app |
| Database | Supabase PostgreSQL in Mumbai (`ap-south-1`), private `seatwise` schema | reached through Supabase's connection pooler |

Both Vercel projects are linked to this repository, so every push to `main` redeploys them.

**How the pieces connect.** The browser only ever talks to the frontend's own address. `frontend/vercel.json` forwards `/api/*` to the API project, the same way the Vite dev server does locally, so no CORS setup is needed. Vercel runs the FastAPI app as a serverless function. It finds the app through `backend/index.py`, which builds it with the same factory used everywhere else; `[tool.vercel]` in `backend/pyproject.toml` points at that file. Vercel installs the dependencies from `pyproject.toml`, and a test keeps that list identical to `requirements.txt`.

**Why a private schema and its own login.** Supabase publishes the `public` schema through its auto-generated web API. The app's tables, including password hashes, live in a separate `seatwise` schema owned by a dedicated `seatwise` login role, so that web API can't reach them. The role's password was set as a SCRAM hash, so the plain password was never sent to the database.

**Deploying your own copy**

1. **Database.** Create a Supabase project, then run this in its SQL editor with a password of your choice:
   ```sql
   create role seatwise login password '<choose a password>';
   grant seatwise to postgres;
   create schema seatwise authorization seatwise;
   alter role seatwise set search_path = seatwise;
   ```
   Create the tables by running `alembic upgrade head` against it from your machine, or paste the output of `alembic upgrade head --sql` into the SQL editor after `set role seatwise;`. Then add demo data and an admin with `python -m app.cli seed` and `python -m app.cli create-admin`, with `DATABASE_URL` pointing at the database.
2. **API.** Import this repository into Vercel with **Root Directory** `backend`. Vercel detects FastAPI. Add two environment variables:
   - `DATABASE_URL`: the **session pooler** connection string from Supabase's **Connect** panel, with user `seatwise.<project-ref>` and your password. The pooler matters because Supabase's direct address is IPv6-only on the free plan, which Vercel can't reach. The `postgresql://` form works as it is.
   - `JWT_SECRET`: a random value of at least 32 characters.
3. **Frontend.** Import the repository again as a second project with **Root Directory** `frontend`. Vercel detects Vite. Change the API address in `frontend/vercel.json` to your API project's domain.

The API also runs on any host that can start a Python process, for example Render, with the start command `alembic upgrade head && uvicorn app.main:create_app --factory --host 0.0.0.0 --port $PORT`. In that setup, set `VITE_API_URL` on the frontend and `CORS_ORIGINS` on the API instead of using the rewrite.

## My AI usage

> **Template for Hardik to fill in.** Everything below the line is yours to write. This section should be in your own words. Delete these notes once done.
>
> The complete, unedited chat history goes in [`prompts/`](prompts/), exported exactly as the tool saves it. Every commit made with AI help carries a `Co-authored-by: Claude` line.

---

**Tools I used**

- _Which tools, which model or version, and for which parts of the project._

**How I used them**

- _Planning: what you asked for, and what you decided yourself (for example the design decisions D1 to D10)._
- _Backend: how the test-first loop worked between you and the AI._
- _Frontend: design direction, components, tests._
- _Reviewing: where you checked, questioned or changed what the AI produced._

**Where I overruled or corrected the AI**

- _Specific moments, if any._

**Reflection**

- _How AI changed your workflow: what was faster, what needed more care, what you'd do differently, and what you learned._
