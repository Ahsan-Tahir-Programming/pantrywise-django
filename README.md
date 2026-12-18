# PantryWise

PantryWise is a Django pantry inventory app that helps households use the food they buy before it expires. Track what's on hand, spot items that need attention, and see what gets used or discarded.

## Why this project

Food waste at home is often a visibility problem: groceries get forgotten because people cannot easily remember what's already in the fridge or when it should be used. PantryWise makes that information easy to record and act on, without claiming estimates it cannot verify.

## Features

- Personal accounts with private, user-scoped inventory.
- Add, edit, search, filter, paginate, and remove pantry items.
- Track quantity, unit, category, storage location, optional expiry date, and notes.
- Dashboard highlighting items expiring within three days and items past their expiry date.
- Log items as used or discarded, with a dated activity history and 30-day summary.
- Secure, POST-only state-changing actions and server-side validation.
- Responsive interface, accessible form labels, and admin support.
- `seed_demo` command for sample data on an existing account.

## Product scope

Item photos and a dark-mode toggle are not required for the core food-waste problem. The current app keeps item entry quick and uses one consistent light theme. Photos could be added later as an optional convenience, with private media storage and upload validation; a theme toggle is a user-preference enhancement rather than a core workflow.

## Run locally

Requires Python 3.12 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo --username <your-username>
python manage.py runserver
```

Open <http://127.0.0.1:8000/> and sign in with the account you created. If you skip `seed_demo`, add your own pantry items from the dashboard.

## Configuration

Development defaults are provided for local use. Before deploying, set a private `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, and `DJANGO_ALLOWED_HOSTS` to your actual hostnames. `DJANGO_DB_NAME` can point SQLite to a different file for local testing. In a direct HTTPS deployment, also set `DJANGO_SECURE_SSL_REDIRECT=true` and `DJANGO_SECURE_HSTS_SECONDS` to an appropriate value after confirming HTTPS works for your entire domain. Only enable `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS` or `DJANGO_SECURE_HSTS_PRELOAD` if every affected host meets the relevant HTTPS requirements. If TLS terminates at a trusted reverse proxy, configure secure redirects at that proxy instead. `DJANGO_TIME_ZONE` can set the timezone used to evaluate expiry dates (defaults to UTC). Use a production-ready database and HTTPS configuration for a public deployment.

## Where to deploy

For a first public portfolio demo, use Render or Railway for the Django web service and a managed PostgreSQL database. PythonAnywhere is another approachable option for a Python web app. Follow your provider's current Django/PostgreSQL deployment guide; provider plans, free tiers, and setup screens change.

Before putting this app on the public internet, add and configure a production database driver, production static-file serving, and a deployment start command. Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, `DJANGO_ALLOWED_HOSTS`, and the HTTPS security settings in the provider's environment configuration, then run `python manage.py migrate` and `python manage.py collectstatic --noinput` as part of deployment. Do not rely on the local SQLite file for hosted user data: a service may use temporary storage, and a local database file is not shared with a hosted app.

## Tests

```powershell
python manage.py check
python manage.py test pantry
```

The tests cover signup, owner isolation, inventory creation and filtering, expiry dashboard counts, and the used/discarded workflow.

## Stack

Python · Django · SQLite (local development) · Django Templates · HTML · CSS

## About `db.sqlite3`

`db.sqlite3` is the local SQLite database. It stores records in a binary database format, so a plain text editor such as VS Code cannot display it as source code. Inspect it using Django admin, a SQLite viewer extension, or a database client. The local database is ignored by Git and should not be used as the production database for a hosted app.

## Portfolio summary

> Built PantryWise, a Django food-waste reduction app with account-scoped pantry inventory, expiry prioritization, search and filtering, and an auditable used/discarded activity log. Added database constraints, authentication, POST-only state changes, responsive templates, demo-data tooling, and tests for data isolation and core workflows.

## Next steps

- Barcode-assisted item entry and receipt imports.
- Household sharing with invitation and role management.
- Shopping-list suggestions based on expiring items.
- Production deployment, PostgreSQL, and automated CI.
# pantrywise-django
Django pantry inventory and expiry management application
