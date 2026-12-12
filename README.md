# Event Ticket Booking System
 
A full-stack event booking application built with test-driven development (TDD). Customers can discover events, book tickets, and manage their bookings. Administrators can create and manage events and seat capacity.
 
## Live Demo
 
- **Frontend (Vercel):** https://event-ticket-booking-xi-ochre.vercel.app/
- **Backend API (Render):** https://event-ticket-booking-5pqq.onrender.com
- **API documentation (Swagger UI):** https://event-ticket-booking-5pqq.onrender.com/docs
- **Health check:** https://event-ticket-booking-5pqq.onrender.com/api/health
 
> The Render free web service may take extra time to respond after inactivity. The live PostgreSQL database is separate from the local Docker database. No administrator credentials are included in this repository.
 
## Features
 
### Customer
- Register and log in using JWT authentication.
- Browse upcoming events and search by name, venue, category, date, and ticket price.
- View event lifecycle states: upcoming, live, closed, and started (when no end time is known).
- Book tickets while the event has not started and enough seats remain.
- View and cancel eligible bookings; cancelled seats return to availability.
 
### Administrator
- Create and update events, including optional end times.
- Manage event details and add seats.
- Remove events through an administrator-only endpoint.
- View and manage events across lifecycle states.
 
### Reliability and Access Control
- Validate event codes, timestamps, prices, and seat counts.
- Enforce authenticated API access and administrator permissions.
- Use database transactions and event-row locking to protect concurrent seat updates.
- Manage PostgreSQL schema changes with Alembic migrations.
 
> **Deletion behavior:** Refer to the current `backend/app/repositories/event.py` and API tests for the exact deployed deletion policy, especially handling of events with existing bookings. This behavior has changed during development and must be verified against the latest production commit.
 
## Technology Stack
 
| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| Database | PostgreSQL 16 locally; Render PostgreSQL in production |
| Authentication | JWT, password hashing |
| Testing | pytest, pytest-cov, FastAPI TestClient |
| Migrations | Alembic |
| Local tooling | Docker Compose, Git |
| Deployment | Vercel (frontend), Render (backend and database) |
 
## Repository Structure
 
```text
event-ticket-booking/
├── backend/
│   ├── app/                 # FastAPI routes, schemas, models, services, repositories
│   ├── alembic/             # Database migrations
│   ├── tests/               # Unit and integration tests
│   └── requirements.txt
├── frontend/                # React + Vite application
├── prompts/                 # AI-assisted development evidence
├── reports/                 # Test and project reports
├── screenshots/             # Application screenshots
├── docker-compose.yml
├── .env.example
└── README.md
```
 
## Run Locally
 
### Prerequisites
- Python (version compatible with the backend dependencies)
- Node.js and npm
- Docker Desktop with Docker Compose
 
### 1. Clone and Configure
 
```bash
git clone https://github.com/chandu038/event-ticket-booking.git
cd event-ticket-booking
```
 
Copy `.env.example` to `.env`, then replace the example PostgreSQL password and JWT secret with your own values. Do not commit `.env`.
 
The example environment uses Docker's internal database host `db`. For a backend running directly on your computer rather than inside Docker, adjust `DATABASE_URL` to use `127.0.0.1:5434`.
 
### 2. Start Local PostgreSQL
 
```bash
docker compose up -d db
```
 
The Compose configuration maps PostgreSQL to local port **5434**.
 
### 3. Start the Backend
 
From the `backend` directory:
 
```bash
python -m venv .venv
# Activate the virtual environment for your shell.
pip install -r requirements.txt
python -m alembic upgrade head
uvicorn app.main:app --reload
```
 
If starting FastAPI directly on your machine, make sure your `.env` contains a reachable local `DATABASE_URL` before running migrations.
 
- API health: http://localhost:8000/api/health
- Swagger UI: http://localhost:8000/docs
 
### 4. Start the Frontend
 
From the `frontend` directory:
 
```bash
npm install
```
 
Create `frontend/.env.local`:
 
```dotenv
VITE_API_URL=http://localhost:8000
```
 
Then run:
 
```bash
npm run dev
```
 
Open http://localhost:5173.
 
## Testing and TDD
 
The project was developed in incremental **RED → GREEN → REFACTOR** cycles:
 
- **RED:** Write an automated test for the intended behavior and confirm it fails for the expected reason.
- **GREEN:** Implement the smallest working change to pass that test.
- **REFACTOR:** Improve the implementation while keeping tests passing.
 
Tested areas include authentication, event creation and validation, event searching, seat availability, booking, cancellation, authorization, and event status behavior.
 
From the `backend` directory, after configuring a separate test database:
 
```bash
python -m pytest -q
python -m pytest --cov=app --cov-report=term-missing
```
 
> **Test database safety:** Configure `TEST_DATABASE_URL` to point to a dedicated test PostgreSQL database. Never run the test suite against production data. Use the latest local pytest output for the actual passing-test count; do not rely on an outdated number.
 
The commit history documents incremental work: https://github.com/chandu038/event-ticket-booking/commits/main
 
## Production Deployment
 
### Backend and Database — Render
 
- PostgreSQL runs as a Render database service.
- The FastAPI Web Service uses the `backend` root directory.
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `python -m alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health-check path:** `/api/health`
- Set `DATABASE_URL` and `JWT_SECRET_KEY` privately in the Render environment. The SQLAlchemy URL should use the driver required by the installed dependencies (for this project, `postgresql+psycopg://...`).
- Allow the Vercel production origin through FastAPI CORS settings.
 
### Frontend — Vercel
 
- Set the project root directory to `frontend`.
- **Build command:** `npm run build`
- **Output directory:** `dist`
- Set the production environment variable:
 
```dotenv
VITE_API_URL=https://event-ticket-booking-5pqq.onrender.com
```
 
Redeploy after changing Vite environment variables because they are embedded at build time.
 
## API Overview
 
| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/auth/register` | Register customer |
| `POST` | `/api/auth/login` | Log in and receive JWT |
| `GET` | `/api/events` | List upcoming events |
| `GET` | `/api/events/search` | Search/filter upcoming events |
| `GET` | `/api/events/by-status?status=live` | List events by lifecycle status |
| `POST` | `/api/events` | Admin: create event |
| `PUT` | `/api/events/{event_id}` | Admin: update event |
| `DELETE` | `/api/events/{event_id}` | Admin: remove event |
| `POST` | `/api/events/{event_id}/add-seats` | Admin: add seats |
| `POST` | `/api/events/{event_id}/book` | Book tickets |
| `GET` | `/api/health` | Health check |
 
For complete request schemas and the latest endpoint list, see the deployed Swagger UI.
 
## AI Usage Disclosure
 
AI tools were used as a development aid for discussing implementation approaches, generating draft code and tests, debugging errors, and improving documentation. Suggested changes were integrated and checked through local development and tests. The `prompts/` directory contains supporting development evidence. Decisions, credentials, database access, deployment configuration, and final validation remain the developer's responsibility.
 
## Assessment Evidence
 
- `prompts/` — AI-assisted development notes and chat exports (where provided).
- `reports/` — Test results and supporting reports.
- `screenshots/` — Frontend and workflow screenshots.
- Git commit history — Incremental changes.
