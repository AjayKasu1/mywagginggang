# Deploying MyWaggingGang to Railway

One container, one URL, one Postgres add-on. Total monthly cost runs about **$10–15** for this workload.

---

## 1. Push the code to GitHub

The repo needs to live on GitHub for Railway's auto-deploy to work.

```bash
# from /Users/ajaykasu/Documents/MyWaggingGang
gh repo create mywagginggang --private --source=. --remote=origin --push
```

If you don't have the `gh` CLI: install with `brew install gh && gh auth login`, or create the repo manually at https://github.com/new and run:

```bash
git remote add origin git@github.com:<your-username>/mywagginggang.git
git push -u origin main
```

## 2. Create the Railway project

1. Sign in at https://railway.app and click **New Project → Deploy from GitHub repo**
2. Pick the `mywagginggang` repo. Railway detects `railway.json` + `Dockerfile` and starts a build.
3. The first build will fail because there's no database yet — that's fine.

## 3. Add Postgres

1. In the project, click **+ New → Database → Add PostgreSQL**
2. Once provisioned, open the Postgres service → **Variables** tab → copy `DATABASE_URL`
3. Switch to the web service → **Variables** tab → click **+ New Variable** → use a *Reference* to the Postgres service's `DATABASE_URL` (Railway has a UI for this — the value should look like `${{Postgres.DATABASE_URL}}`)
4. The web service redeploys automatically. Migrations + seed run on first boot.

## 4. Required secrets

Set these in the web service's **Variables** tab. None of them prevent boot — the app falls back to mock adapters if a secret is missing — but you'll want them for real use:

| Variable | Required for | Where to get it |
|---|---|---|
| `SECRET_KEY` | JWT signing | `openssl rand -hex 32` (run locally, paste into Railway) |
| `SEED_ADMIN_EMAIL` | first-boot admin | your email (default: `mywagginggang@gmail.com`) |
| `SEED_ADMIN_PASSWORD` | first-boot admin | **strong password** — the seeded admin can change it after |
| `GEMINI_API_KEY` + `AI_PARSER_ADAPTER=real` | free-text booking + walk summaries | https://aistudio.google.com/apikey |
| `GOOGLE_MAPS_API_KEY` + `ROUTING_ADAPTER=real` | real travel times | https://console.cloud.google.com/google/maps-apis (enable Distance Matrix + Directions) |
| `STRIPE_SECRET_KEY` + `STRIPE_WEBHOOK_SECRET` + `PAYMENTS_ADAPTER=real` | card payments | https://dashboard.stripe.com/apikeys |
| `TWILIO_ACCOUNT_SID` + `TWILIO_AUTH_TOKEN` + `TWILIO_FROM_NUMBER` + `NOTIFICATION_ADAPTER=real` | SMS | https://console.twilio.com |
| `GOOGLE_CALENDAR_CLIENT_ID` + `GOOGLE_CALENDAR_CLIENT_SECRET` + `CALENDAR_ADAPTER=real` | calendar sync | https://console.cloud.google.com/apis/credentials |

## 5. Get your public URL

After the first successful deploy:
- Web service → **Settings** → **Networking** → **Generate Domain**
- Railway gives you `mywagginggang-production-xxxx.up.railway.app`
- Visit it. Sign in with the seeded admin credentials. Done.

## 6. Wire webhooks back to Railway

Once the URL is live, the integrations need to know about it:

| Integration | Where to paste your Railway URL |
|---|---|
| **Stripe webhooks** | Stripe Dashboard → Developers → Webhooks → Add endpoint → `https://<your-railway-url>/api/payments/webhook/stripe` → events: `checkout.session.completed`, `payment_link.payment_succeeded` → copy the signing secret into `STRIPE_WEBHOOK_SECRET` |
| **Google Calendar OAuth** | GCP Console → OAuth credentials → add `https://<your-railway-url>/api/calendar/oauth/callback` to the Authorized redirect URIs → update `GOOGLE_CALENDAR_REDIRECT_URI` env var to match |
| **Twilio inbound SMS** (optional) | Twilio Console → Phone Numbers → your number → Messaging webhook → POST to `https://<your-railway-url>/api/sms/incoming` *(handler not built yet — see Step 7 in the build order)* |

## 7. Custom domain (optional)

When you're ready to swap `xxx.up.railway.app` for `app.mywagginggang.com`:

1. Web service → **Settings** → **Networking** → **Add Custom Domain**
2. Add the CNAME record Railway shows you to your DNS
3. Re-run step 6 with the new URL (Stripe + Google must use the canonical URL)

## How redeploys work

`git push origin main` → Railway builds the Dockerfile → runs migrations → runs the production-safe seed (no-op if data exists) → boots uvicorn → flips traffic when `/api/health` returns 200.

Zero-downtime is automatic for single-replica deployments because Railway waits for the new container to be healthy before terminating the old one.

## Operational notes

- **Single replica only** — APScheduler runs in-process, so multiple replicas would multi-fire jobs. Railway's default of 1 replica is correct; don't change `numReplicas` in `railway.json` without moving jobs to a dedicated worker.
- **Backups** — Railway snapshots Postgres daily on paid plans. For belt-and-suspenders, run `pg_dump` from your laptop weekly and stash to S3/Drive.
- **Logs** — `railway logs --tail` from the CLI, or the Logs tab in the web UI.
- **Local dev still works** — `docker compose up` is unchanged. Production-only changes (static-file serving, proxy headers) only activate when the `static/` directory exists, which only the production Dockerfile creates.
