# Smart Tour Booking and Local Travel Marketplace — Travel Mate

A responsive Django MVP connecting travellers with travel agencies and admin-approved local guides and tour operators. The seeded multi-location Karnataka-Goa tours, package prices, custom quotations, bookings, and EMI estimates are illustrative examples, not live offers.

## Features

- Customer registration, login and saved booking list.
- Search by destination and total group budget; package prices are shown per person.
- Destination-based local marketplace with separate local-provider registration, admin approval, provider dashboards, and package management.
- Compare up to three agency or local-provider packages by price, group pricing, accommodation, meals, transport, guide services, sightseeing, and facilities.
- Customer-authenticated custom trip requests with provider quotations, side-by-side proposal details, and a demo quote-selection flow.
- Rules-based smart trip planner with sample package matches, an illustrative budget split, a flexible day outline, seasonal destination ideas and emergency/map links.
- Custom Kerala tour selection across all 14 districts and grouped sample tourist locations; budget estimates adjust to the selected group size.
- Illustrative multi-location Karnataka-Goa packages with varied sample rates, inspired by the supplied tour brochures.
- Nearest-next-stop route ordering from traveller-supplied coordinates, plus an external map search for available destination imagery and Street View.
- Lowest-listed-price highlight in package comparisons.
- Tour details and traveller count booking flow.
- Full payment or EMI estimates with an optional advance, sample interest rate, monthly due dates and schedule.
- Group cost shares with a customer-controlled demo payment-status tracker.
- Demo reward points that accumulate on bookings and can be redeemed as a discount on a later booking.
- Agency and local-provider registration, admin approval, package create/edit/delete, and recent booking lists.
- Optional package total-price tiers for groups of 2, 4, and 6; other group sizes use the listed per-person rate.
- Provider package-photo uploads with image validation, a 5 MB limit, and local development media storage.
- Django admin for users, agencies, local providers, packages, custom requests, quotations, bookings, EMI plans, and demo payment records.
- SQLite by default; optional MySQL configuration via environment variables.

## Run locally (Windows PowerShell)

1. Create and activate a virtual environment, then install dependencies:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Create the local database and add illustrative tours:

   ```powershell
   py manage.py migrate
   py manage.py seed_demo
   ```

3. Create an admin account and start Django:

   ```powershell
   py manage.py createsuperuser
   py manage.py runserver
   ```

4. Open `http://127.0.0.1:8000/`. Admin tools are available at `/admin/`.

The sample agency usernames are `greenholidays`, `keralatravels`, `exploreindia` and `coconutcoast`; each seeded agency password is `demo-pass-123`. The password is for local demonstration only. Agency and local provider registrations require approval in Django admin before packages appear publicly. Register local providers at `/local-provider/register/`, then approve them under **Local providers** in `/admin/`.

## Optional MySQL

Install and configure a MySQL server, copy `.env.example` to `.env`, and set `DB_ENGINE=mysql` plus the database name, user, password, host and port. The app uses PyMySQL for Windows-friendly MySQL connectivity. Keep credentials and a production `SECRET_KEY` out of source control. SQLite remains the default when `DB_ENGINE` is omitted.

## Demo feature and payment scope

Planner suggestions and budget distributions are rules-based illustrations, not AI output or quotations. Custom requests and provider quotations are demo records; selecting a quotation does not create a booking or verify provider availability. Seasonal suggestions are general guidance, not live weather forecasts. Route ordering uses straight-line distances between coordinates and does not account for roads, traffic or accessibility. Destination preview and hospital links open external map searches; information and coverage may be incomplete. For emergencies in India, call 112 and verify local services.

EMI is an estimate calculated from the balance after any advance and rewards discount, duration and a sample annual interest rate. Reward points, group shares, due dates, bookings and payment statuses are demo-only. No lender, payment gateway, financing agreement, live weather service or instalment collection is connected. Do not treat sample rates or bookings as actual travel or financial terms.

## Tests

Run the test suite with:

```powershell
py manage.py test
```

## Stack

Python, Django, Django templates, HTML, CSS, vanilla JavaScript, SQLite (default) / optional MySQL.

## Vercel deployment

The repository includes a Vercel serverless entry point at `api/index.py` and routing in `vercel.json`. On Vercel, SQLite demo data is created in ephemeral storage, so bookings and admin changes are not persistent across deployments or cold starts. Use a persistent database and external media storage for a production deployment.
