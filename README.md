# MyWaggingGang

Internal operations tool for **MyWaggingGang** — dog walking + pet sitting in Downtown Manhattan (Tribeca / BPC / FiDi).

📞 646-220-6393 · ✉️ mywagginggang@gmail.com

Replaces a chaotic shared Google Calendar with structured scheduling, dispatch, payments, and SMS automation.

## Quick start

```bash
cp .env.example .env       # works out of the box with mock adapters
docker compose up --build
```

- Admin dashboard: http://localhost:5173
- API docs: http://localhost:8000/docs
- Default login: `admin@mywagginggang.local` / `changeme` (override via `.env`)

The seed script preloads 8 walkers, ~50 dogs, ~30 customers, ~60 historical walks across the last 14 days, and today's 12 scheduled walks from the real roster (Ace, Bailey, Banksy, Bear & Gofer, Buddy, …).

## Architecture

Every external integration sits behind a service interface with **two adapters**:

| Service             | Mock adapter (default)           | Real adapter                                                                 |
|---------------------|----------------------------------|------------------------------------------------------------------------------|
| `AIParserService`   | Canned regex parses              | Gemini API (`gemini-2.0-flash`)                                              |
| `RoutingService`    | Haversine distance estimates     | Google Distance Matrix + Directions (Route Optimization API ready to swap in) |
| `NotificationService` | Logs to stdout + DB           | Twilio SMS                                                                   |
| `PaymentsService`   | Fake payment links + auto-paid   | Stripe Payment Links + webhooks                                              |
| `CalendarSyncService` | In-memory store + fixtures    | Google Calendar API (OAuth two-way sync)                                     |

Swap any adapter individually by editing `.env` (`AI_PARSER_ADAPTER=real`, etc.).

This means the entire app — including SMS dispatch, payment flow, and walk summaries — runs end-to-end with **no API keys** required for local development.

## Folder layout

```
/backend          FastAPI + SQLAlchemy + Alembic
  /app
    /api          Route handlers grouped by resource
    /core         Config, security, deps
    /db           Session, base, seed
    /jobs         APScheduler tasks (6am dispatch, etc.)
    /models       SQLAlchemy ORM models
    /prompts      Gemini prompt templates (kept in code, not in services)
    /schemas      Pydantic request/response schemas
    /services     Service interfaces + adapters
  /alembic        Migrations
  /tests
/frontend         Vite + React + TS + Tailwind
  /src
    /api          Typed API client
    /components   Shared UI
    /hooks
    /lib          utils
    /pages        Route components
    /types
/infra            Deployment configs (placeholder)
/docs             Architecture notes
```

## Getting real API keys

| Integration       | Where to get the key                                                                | Notes                                                                                   |
|-------------------|--------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------|
| Gemini            | https://aistudio.google.com/apikey                                                  | Free tier is enough for this workload. Set `GEMINI_API_KEY` and `AI_PARSER_ADAPTER=real`. |
| Google Maps       | https://console.cloud.google.com/google/maps-apis                                   | Enable Distance Matrix, Directions, Maps JS. Set `GOOGLE_MAPS_API_KEY` + `VITE_GOOGLE_MAPS_API_KEY` and `ROUTING_ADAPTER=real`. |
| Google Calendar   | https://console.cloud.google.com/apis/credentials → OAuth 2.0 Client ID             | Add `http://localhost:8000/api/calendar/oauth/callback` as redirect URI. Set `CALENDAR_ADAPTER=real`. |
| Stripe            | https://dashboard.stripe.com/test/apikeys                                           | Use test keys first. Set `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PUBLISHABLE_KEY` and `PAYMENTS_ADAPTER=real`. |
| Twilio            | https://console.twilio.com/                                                         | Buy or borrow a US number. Set `TWILIO_*` and `NOTIFICATION_ADAPTER=real`.              |

## Production deploy

Step-by-step Railway + GitHub guide: **[docs/DEPLOY_RAILWAY.md](docs/DEPLOY_RAILWAY.md)**.

Single Docker container serves both the API and the React frontend. Postgres runs as a Railway add-on. Total cost ~$10–15/month for this workload.

## Build status

Build is incremental — see `docs/BUILD_STATUS.md` for what's wired vs stubbed (`# TODO:` markers in code mark each integration handoff point).

## Common commands

```bash
# Backend
docker compose exec backend alembic revision --autogenerate -m "msg"
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.db.seed --reset

# Frontend
docker compose exec frontend npm run lint
docker compose exec frontend npm run build

# Reset everything
docker compose down -v && docker compose up --build
```
