# Decision Ease

Less overthinking, more living. A Flask web app (installable on phones as a PWA) that helps
with everyday decisions: **Meals**, **Tasks** and **Wardrobe**.

**Status:** Step 1 (foundation) is done: secure login, database, installable app, deployment setup.
Meals is next, then Tasks, then Wardrobe.

## What is inside

| Part | Tech |
|---|---|
| Backend | Flask (blueprints: `main`, `auth`) |
| Database | PostgreSQL in production, SQLite locally. SQLAlchemy + Alembic migrations |
| Login | Flask-Login, Argon2 password hashing |
| Security | CSRF protection, rate limiting, strict CSP + security headers, HTTPS-only cookies |
| Installable app | `manifest.webmanifest`, service worker, icons |

## Run it on your computer (Windows PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env
```

Open `.env` and set `SECRET_KEY` (generate one: `python -c "import secrets; print(secrets.token_hex(32))"`).
Keep `FLASK_ENV=development` and leave `DATABASE_URL` empty for local testing.

```powershell
$env:FLASK_APP = "wsgi.py"
flask db upgrade     # creates the local database
flask run            # open http://127.0.0.1:5000
```

Run the tests any time with `python -m pytest`.

## Deploy for free (Render + Neon)

1. **Put the code on GitHub** (private repo is fine). Check that `.env` is NOT uploaded: it is in `.gitignore`.
   Turn on two-factor authentication on your GitHub account.
2. **Create the database on Neon** (neon.com, free): new project, then copy the *connection string*
   (it starts with `postgresql://` and ends with `sslmode=require`).
3. **Create the web service on Render** (render.com): *New > Blueprint*, pick your GitHub repo.
   Render reads `render.yaml`. When asked for `DATABASE_URL`, paste the Neon string.
   `SECRET_KEY` is generated for you.
4. Wait for the first deploy. Your app is live at `https://decision-ease.onrender.com` (or similar).
5. Open it on your phone: **Android/Chrome** > menu > *Install app*. **iPhone/Safari** > Share > *Add to Home Screen*.

Notes about free hosting: the app goes to sleep when nobody uses it, so the first visit after a quiet
period can take about a minute. Free-tier limits change, so check each provider's pricing page.

## Security notes

- Passwords are hashed with Argon2. They are never stored or logged in plain text.
- Every form has a CSRF token. Login and sign-up are rate-limited.
- Secrets live in environment variables, not in the code. In production the app refuses to start without `SECRET_KEY`.
- The service worker never stores logged-in pages on the device, only public CSS/JS/icons.
- Users can download or permanently delete their data from the Account page.
- Keep dependencies updated (`pip list --outdated`) and use strong passwords + 2FA on GitHub, Render and Neon.
- Rate limits are kept in memory, which is fine for one server. If you ever run several, move them to Redis.

## Project layout

```
app/
  __init__.py        app factory, security headers
  config.py          dev / production / test settings
  models.py          User model
  auth/              sign up, log in, log out
  main/              home, module pages, account, PWA routes
  templates/         HTML pages
  static/            CSS, JS, icons, manifest, service worker
migrations/          database migrations
tests/               automated tests
render.yaml          deployment settings
wsgi.py              entry point used by the server
```

## Next steps

1. **Meals**: recipes data, halal + allergy filters (checked in code, not by AI), time/mood/ingredients, AI suggestions.
2. **Tasks**: Eisenhower matrix, reminders, calendar export.
3. **Wardrobe**: items, photo upload, outfit generator.
