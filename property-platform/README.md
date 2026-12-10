# PropertyHub — UAE / Dubai property marketplace

A professional **all-property** marketplace localised for the **United Arab Emirates (Dubai)** —
**real estate** (houses, apartments, commercial), **vehicles** (cars, SUVs/4x4, motorcycles),
**land** (residential, commercial, agricultural, industrial plots), **car spare parts**, and **other** —
with **property search + interactive map**, owner contact channels (WhatsApp, Facebook, Instagram, TikTok, …),
listing management, client accounts, reviews, and an AI assistant.

**Stack:** Python · Django 5 · SQLite · HTML / CSS / JavaScript · Tailwind CSS

## Localised for UAE / Dubai standards
- **Currency:** United Arab Emirates Dirham (**AED**); default country **United Arab Emirates (AE)**; phone **+971**.
- **Time zone:** `Asia/Dubai`. **Languages:** English (default) + **Arabic with RTL**; footer language switcher.
- **Regulatory trust:** Dubai Land Department (**DLD**) / Real Estate Regulatory Agency (**RERA**) notices, RERA-aligned advertising disclaimer on every listing, links to `dubailand.gov.ae`; separate **Terms**, **Privacy** (UAE PDPL No. 45 of 2021), **Accessibility** and **RERA/DLD disclaimer** pages.
- **Accessibility:** targets **WCAG 2.1 AA** + UAE accessibility standards — semantic HTML, landmarks, visible focus, AA contrast, keyboard operability, labelled forms, reduced-motion, no colour-only meaning.
- **Responsive:** every page works on **all device sizes**; fluid grids, responsive tables, touch-friendly targets, `viewport-fit`, no horizontal scrolling; responsive Django admin.
- **Design system:** professional **Emirates-Navy + Dubai-Gold**; per-role dashboard accents; Tailwind CSS.

## Marketplace structure (four sections)
One shared listing system + **category-specific attributes** (`attributes` JSON):
- **Real estate:** `HOUSE`, `APARTMENT`, `COMMERCIAL` — bedrooms, bathrooms, area_m2, furnished, parking.
- **Vehicles:** `CAR`, `SUV`, `MOTORCYCLE` — brand, year, mileage, transmission, fuel_type, condition.
- **Land:** `LAND` — area_m2, land_use (residential/commercial/agricultural/industrial).
- **Car spare parts:** `CAR_SPARE_PARTS` — part_number, compatible_with, condition, stock, warranty.
- **Other.** Type **SALE / RENT**.
Nav: **Home · Browse Properties · Cars · Land · Spare Parts · Map Search · About Us · Contact Us · Sign In · Create Account**. Search works without an account. One unified Sign In routes Client, Owner/Agent, Admin, and Superadmin users to their permitted dashboard; new public registration creates Client accounts. **Sell or Advertise** appears for eligible authenticated sellers or when multi-seller mode permits it.

## Single owner + superadmin
Public sign-up (`/client/accounts/register/`) **always creates a client account**; it cannot self-elevate.
One platform owner runs the site as **administrator + superadministrator**:
```bash
python manage.py setup_admin --username you --email you@example.com   # Website Admin + Superadmin
# or: python manage.py createsuperuser
```
- **Client dashboard** `/client/` — saved, conversations, viewings, applications, notifications, profile, reviews.
- **Owner / Seller dashboard** `/owner/` — listings, inquiries, appointments, applications, financial records, channels, analytics.
- **Website Admin** `/admin/` — **professional monitoring dashboard** + listing management, accounts, moderation, inquiries, support, reviews, financial, audit, settings.
- **Superadmin** `/django-admin/` — full Django administration + platform monitoring + audit logs.
- **`OWNER` role** can also publish listings; **`apps.accounts.permissions`**. `setup_admin` + `SuperuserOnlyAdminMiddleware`.

## Reviews
Clients can submit/edit one review per category → **pending → approved** (`/reviews/`); **owner/admin can give reviews** `/reviews/give/` + Django admin `Review`; moderation `/reviews/manage/`; approved on home. See also `apps.social`.

## Photos & professional image management
Real royalty-free photos; `ListingImage` `position` + `alt_text`; **set cover / reorder / alt-text / remove**; owner + admin + superadmin; `apps.listings.services.images`. Up to 10, ≤5MB.

## Quick start (development)
Create and activate the virtual environment with the commands for your shell:

```bash
python -m venv .venv
source .venv/bin/activate
```

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Then run the remaining setup commands:
```shell
pip install -r requirements.txt
python manage.py migrate
python scripts/seed_demo_data.py
python manage.py setup_admin --username you --email you@example.com
python manage.py runserver
npm install
npm run css:build
```
The development server is available at http://127.0.0.1:8000. Demo data includes Dubai listings and photos (development only).
Compiled `static/css/output.css` included. Arabic `.po`→`.mo`: `python tools/msgfmt.py locale/ar/LC_MESSAGES/django.po` (pure-Python). Demo `admin`/`owner`/`website_admin`/`client`, password `demo12345!`, **dev only**.

## Localisation & legal
`/terms`, `/privacy`, `/accessibility`, `/rera-disclaimer`. Branding `SiteSettings`. `SITE_NAME`, `DEFAULT_CURRENCY`, `DEFAULT_COUNTRY_CODE`, `PLATFORM_REGION`, `DJANGO_TIME_ZONE`, `LEGAL_CONTACT_EMAIL`. See `docs/UAE_COMPLIANCE.md`, `docs/ARCHITECTURE.md`, `docs/API.md`, `docs/DEPLOYMENT.md`, `docs/adr/`.

## Testing
```bash
make test    # full pytest suite
make lint    # ruff
make css     # build Tailwind
```
