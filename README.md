# Decision Ease

Less overthinking, more living. A Flask web app (installable on phones as a PWA) that helps
with everyday decisions: **Meals**, **Tasks** and **Wardrobe**.

**Status:** Foundation done (secure login, database, installable app, deployment). Meals is working end to end:
500+ recipes, dietary profile (encrypted), "Just pick for me", pantry mode, favourites. Tasks works too (see below). Wardrobe comes last.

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

## Meals: how it works

- **Ingredients carry the safety flags** (allergens, halal / not halal / check the label, vegetarian). A recipe's
  safety is always worked out from what is really in it, never typed by hand.
- Every recipe ingredient is **core**, **flexible** or **optional**. When something conflicts with a person's
  profile, the engine swaps it for a substitute written for *that* recipe (and checked against the profile too),
  leaves an optional item out, or hides the recipe when nothing works. More than two real swaps also hides it.
- "Check the label" items (cheese rennet, some soy sauces...) never hide a recipe. They show a note instead.
- Meat is assumed to be bought halal-certified.

Useful commands (after `flask db upgrade`):

```powershell
flask meals validate                      # check the recipe data for mistakes
flask meals seed                          # load recipes into the database (safe to repeat)
flask meals show pad-kra-pao --halal      # see one recipe as a halal user would
flask meals suggest --halal --meal dinner --minutes 30 --mood tired
flask meals suggest --have eggs --have tomato --have onion      # cook with what I have
```

Recipes live in `app/meals/data/`. After adding or editing one, run `flask meals validate`. It checks units,
ingredients, timings, unused ingredients, food-safety wording and more before anything reaches the database.

## Encrypting allergies and diet choices

A person's halal, vegetarian and allergy choices are encrypted before they are saved. Generate a key once:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Put it in Render as the environment variable `DATA_ENCRYPTION_KEY` (and in your local `.env` if you like).
**Set it before real people save their profiles.** Changing or adding the key later makes already-saved profiles
unreadable, and those people would have to enter them again. If you ever need to replace the key, put the new key
first and keep the old one after a comma (`NEW,OLD`) so old data stays readable. Without this variable the app
derives a key from `SECRET_KEY`, which works but is less flexible.

If a saved profile can't be decrypted, the app asks the person to set it again. It never guesses where allergies
are concerned.

## Growing the recipe library toward 1,000

More recipes only help if they are spread well. Run this to see where the library is thin:

```powershell
flask meals coverage
```

It compares the library with a plan for 1,000 recipes (how many breakfasts, quick dinners, desserts, recipes per
cuisine, and how many stay usable for vegetarian, dairy-free, gluten-free and other diets) and lists the biggest gaps
to write next. Add recipes in `app/meals/data/`, run `flask meals validate`, then `flask meals seed`.

The app keeps an in-memory copy of the recipes (refreshed every 5 minutes and after each deploy), so clicks stay
fast with 1,000 recipes: about 4 ms per suggestion after the first.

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
  meals/             recipes, ingredients, filtering engine, seed data, CLI tools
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

1. **Meals screens**: the four-question form, "Just pick for me", recipe pages, dietary profile, favourites; then more recipes.
2. **Tasks**: Eisenhower matrix, reminders, calendar export.
3. **Wardrobe**: items, photo upload, outfit generator.

## Tasks: how it works

- **The Eisenhower matrix runs behind the scenes.** The person only says how much a task matters (1 to 3) and,
  optionally, a due date. "Urgent" is worked out from the date (due within two days, or late), and the task lands in
  one of four boxes: Do now, Plan it, Quick or hand off, Maybe later.
- **"Do this next"** blends importance, deadline, the person's mood (light tasks on a tired day, heavy ones when
  energetic) and the time they have. Rules live in `app/tasks/engine.py` and are pure functions with tests.
- **Mood never hides what matters.** A task that is really important and due within three days, or important and
  due within a day (or late), is always picked first, with a kind message and a small first step.
  "Not this one" skips a task, but anything pressing stays visible under "Don't forget".
- **Privacy:** a task's title and notes are stored encrypted (same key as dietary profiles). Only importance,
  date and size are plain columns. Tasks are included in "Download my data" and deleted with the account.
- **Calendar:** each task with a date can be downloaded as an `.ics` file (reminders at 9:00 the day before and on
  the day) or opened in Google Calendar. "Today" uses the browser's time zone, sent in a small cookie by `tasks.js`.
- Not built yet: push notifications (the free host sleeps, so they need an outside scheduler), recurring tasks.

## Email: password reset and confirmation

- **Forgot password:** the login page links to it. It always answers the same way whether or not the email has an
  account, so it can't be used to find out who is registered. Reset links work **once** and last **1 hour**.
- **Changing or resetting a password logs out every other device** (each login carries a version number that the
  password change bumps).
- **Email confirmation:** a link is emailed at sign-up (valid 48 hours). Until it's clicked, a banner offers to resend it.
  The app does not lock anyone out for being unconfirmed. Resetting a password through the emailed link also confirms the address.
- **Switched off unless configured.** With no `BREVO_API_KEY` and `MAIL_FROM_EMAIL`, none of this shows up and nothing breaks.
  Locally (`FLASK_ENV=development`) the emails are printed in the terminal.
- **Why Brevo and not SMTP:** Render's free plan blocks SMTP ports (25, 465, 587), so email goes over HTTPS to Brevo's API.
- **Links:** built from `APP_BASE_URL` (or Render's own hostname), never from the request, so a forged Host header can't
  point a reset link somewhere else.

### Set it up

1. Create a free account at brevo.com. Under *Senders* add the address you want emails to come from and confirm it
   from the email Brevo sends. (Menu names change, so look for "Senders" in the settings.)
2. Create an API key (look for *SMTP & API*, then *API keys*). Treat it like a password.
3. In Render, open your service, **Environment**, and add `BREVO_API_KEY`, `MAIL_FROM_EMAIL` (the verified sender) and
   `APP_BASE_URL` (your `https://....onrender.com` address, no slash at the end). Render redeploys.
4. Log in, check for the confirmation email, and try *Forgot your password?* with a test account.

Emails from a free address like Gmail may land in spam. A custom domain verified with Brevo is better when you launch.


## Guest mode: trying it without an account

Anyone can open Meals and Wardrobe and get suggestions without signing up. Saving things needs an account.

| | Guest | Account |
|---|---|---|
| Wardrobe: "Just pick for me", tell us about your day, style one piece | Yes | Yes |
| Wardrobe: your own clothes and photos, weather for your city | No | Yes |
| Meals: pick, filters, recipes, "cook with what I have" | Yes, after answering the dietary question | Yes |
| Meals: saved dietary needs, favourites, recently viewed | No | Yes |
| Tasks | A preview page only | Everything |

How it works:
- A guest's dietary needs and style live only in the signed session cookie in their own browser. **Nothing about a guest is written to the database.** The cookie ends when the browser closes, so a guest answers the dietary question again next visit. Meals still never suggests anything before that question is answered.
- Everything read back from the cookie is validated again, because a cookie is user-controlled data.
- If a guest signs up, their dietary needs and style choices are saved to the new account (encrypted).
- Guests get no weather or city lookup, because those call an outside service. They pick the weather with the buttons.
- Guest-only rate limits apply to the pick forms (Meals 120 per hour, Wardrobe 60 per hour), on top of the app-wide limit. They are kept in memory, like the login limits.
- Sign-up and log-in pages accept `?next=` so people return to the page they came from.

## Wardrobe: how it works

- **Pieces.** Each piece of clothing is a kind (shirt, kurta, jeans...), a main colour and a pattern. A photo is optional.
  There is no free-text field, so nothing personal ends up in the clothes list.
- **Photos.** Uploaded photos are checked, shrunk to at most 1000 px, turned into WebP and stripped of all metadata
  (including location). They are stored in the database (`wardrobe_photos`), kept apart from the item rows so lists never
  load image bytes. They are only served to their owner, with `Cache-Control: private` and an ETag. Limits: 8 MB per
  upload, 150 pieces and about 30 MB of photos per person. Neon's free plan has 1 GB of storage and 5 GB a month of
  data transfer shared by everything, so if you grow, move photos to object storage (the photo code is in
  `app/wardrobe/images.py` and `routes.py`).
- **Outfits.** `app/wardrobe/engine.py` is plain rules, no AI. "Just pick for me" works with an empty wardrobe: it suggests pieces that fit the occasion, weather, cultural style, vibe and Modest option, marks them "Suggested" with a search link, and always prefers pieces you own. It uses: weather, colour harmony, occasion, cultural style, personal
  vibe and a modest option. "Style one piece" works for a saved piece or one you only describe.
- **Style settings** (cultures, vibes, modest, rounded place) are saved encrypted in `wardrobe_profiles`.
- **Weather** comes from Open-Meteo. Its free plan is for non-commercial use, so you need a paid plan if you charge for
  the app. If it can't be reached, the app assumes a mild day.
- **Shopping.** For now these are web search links, not product listings.
- The rules are style guidelines that I have not tested with real people. Tell me which suggestions feel off.
