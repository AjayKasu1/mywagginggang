# Build status

Tracks what's wired vs stubbed at each step of the build order.

| Step | Area                                  | Status           | Notes |
|------|---------------------------------------|------------------|-------|
| 1    | Architecture + folder layout          | ✅ done          | Docker, env, README |
| 2    | Data models + Alembic + seed          | ✅ done          | All tables, real roster of dogs |
| 3    | Backend CRUD + JWT auth               | ✅ done          | Admin + walker roles |
| 4    | Service layer + mock adapters         | ✅ done          | All 6 services, mocks fully working |
| 5    | Frontend skeleton                     | ✅ done          | Vite + React + Tailwind + auth |
| 6    | Frontend pages                        | ✅ done          | Today / Walks / Walkers / Schedule / Customers / Payments / Map / Settings |
| 7    | Background jobs (APScheduler)         | 🟡 stub          | 6am dispatch, reminders — wired but inert until real adapters |
| 8    | Walker mobile view                    | 🟡 stub          | Mobile route exists, one-tap actions pending |
| 9    | Real adapter swaps                    | ⛔ TODO          | `# TODO:` markers in each `*_real.py` file |
| 10   | Deployment notes                      | ⛔ TODO          | local docker compose only |
