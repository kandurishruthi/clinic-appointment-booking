# Clinic Appointment Booking System

A full-stack appointment booking starter built with React + Vite, FastAPI, SQLAlchemy, PostgreSQL, and JWT authentication.

## Features
- Patient registration and login (JWT access tokens).
- Role-based access: `patient` and `admin`.
- Browse available future appointment slots.
- Book, reschedule, and cancel your own appointments.
- View personal booking history.
- Admin slot creation/deactivation and appointment management.
- Server-side validation and protection against double booking.
- Backend tests and a small frontend test.
- SQL migration script and Docker Compose for PostgreSQL.

## Requirements
- Python 3.10+
- Node.js 18+
- Docker Desktop (recommended) or PostgreSQL 14+

## 1. Configure the backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux
```

Edit `.env` and set a long random `JWT_SECRET_KEY`. The default database URL is suitable for the included Docker Compose service.

Start PostgreSQL from the project root:

```bash
docker compose up -d db
```

Create the schema:

```bash
cd backend
python -m app.init_db
```

Start the API:

```bash
uvicorn app.main:app --reload
```

API docs: http://127.0.0.1:8000/docs

## 2. Create an admin account

Register a normal account using the API or UI. Then promote that account in PostgreSQL:

```sql
UPDATE users SET role = 'admin' WHERE email = 'admin@example.com';
```

For example, with Docker:

```bash
docker compose exec db psql -U clinic_user -d clinic_booking
```

Never expose an admin-registration endpoint publicly in a production deployment.

## 3. Start the frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Vite proxies `/api` requests to the FastAPI server at `http://127.0.0.1:8000`, so the browser does not need a separate CORS configuration for local development.

To use a different backend URL, set `VITE_API_URL` in the frontend environment (for example, `VITE_API_URL=https://api.example.com`) and restart Vite. When connecting directly to a backend from a deployed frontend, configure the backend's `CORS_ORIGINS` to include the frontend's origin.

## 4. Run tests

Backend:

```bash
cd backend
pytest
```

Frontend:

```bash
cd frontend
npm test
```

## API overview

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/auth/register` | Public | Create patient account |
| POST | `/auth/login` | Public | Obtain JWT |
| GET | `/slots` | Authenticated | List available slots |
| POST | `/slots` | Admin | Create a slot |
| PATCH | `/slots/{slot_id}` | Admin | Activate/deactivate slot |
| POST | `/appointments` | Patient | Book a slot |
| GET | `/appointments/me` | Patient | Own appointment history |
| PATCH | `/appointments/{id}/reschedule` | Owner | Move own booking |
| PATCH | `/appointments/{id}/cancel` | Owner/Admin | Cancel booking |
| GET | `/admin/appointments` | Admin | View all bookings |
| PATCH | `/admin/appointments/{id}/status` | Admin | Update booking status |

## Database design

- `users`: unique email, password hash, role.
- `appointment_slots`: start/end timestamps, active flag.
- `appointments`: patient, slot, status, created timestamp.

A partial unique index on active appointment slot IDs prevents concurrent double booking at the database layer. The booking endpoint also locks the slot row during booking.

## Important production hardening

This is an educational assignment implementation. Before production use:
- Set a strong secret in a secret manager and rotate it.
- Serve only over HTTPS; configure secure cookies or an appropriate token storage strategy.
- Add rate limiting, email verification, password reset, audit logging, backups, monitoring, and privacy controls.
- Configure CORS to only trusted origins.
- Use Alembic migrations for ongoing schema evolution; the included SQL migration is a simple initial migration.
- Add timezone-aware clinic scheduling and payment/notification integrations if required.
