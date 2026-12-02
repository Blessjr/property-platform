# UAE / Dubai compliance & localisation

PropertyHub is localised for the **United Arab Emirates**, with Dubai as the primary market, while remaining a
single-owner professional platform. This document records the standards applied and where to configure them.

## Localisation

| Concern | Default | Setting |
|---|---|---|
| Currency | **AED** (United Arab Emirates Dirham, ISO-4217 784) | `DEFAULT_CURRENCY`, per-listing `currency` |
| Country | **AE** (United Arab Emirates, ISO-3166-1 alpha-2) | `DEFAULT_COUNTRY_CODE`, per-listing `country` |
| Phone | **+971** UAE numbering; international E.164 | `phonenumbers`, region `AE` |
| Time zone | **Asia/Dubai** (GST, UTC+4) | `DJANGO_TIME_ZONE` |
| Language | **English** (default) + **Arabic**; Arabic served **RTL** | `LANGUAGES`, `LocaleMiddleware`, `dir`/`lang`, `locale/ar` |
| Region label | Dubai, United Arab Emirates | `PLATFORM_REGION`, `PLATFORM_COUNTRY` |
| Site name | PropertyHub | `SITE_NAME`, `SiteSettings.site_name` |

Prices are formatted with `money` (thousands separator, integer + currency code) and are never converted between
currencies; multi-currency totals are grouped, not summed.

## Property regulation (DLD / RERA)

- **Dubai Land Department (DLD)** — `dubailand.gov.ae`; title-deed & registration reference; **4% DLD registration
  fee** for buyers; **5% annual land rent + 2% administration fee** note for rentals where applicable.
- **RERA** — Real Estate Regulatory Agency (RERA); advertising must be accurate; verify broker/agent registration;
  advertising permits (Trakheesi) are the publisher's responsibility. We do not issue DLD registration or guarantee
  RERA compliance for any publisher.
- A **RERA-compliant disclaimer** (`RERA_DISCLAIMER`) appears in the footer and on every listing; link to
  `/rera-disclaimer/`. Listing info is **marketing only**, not an offer/contract; prices/availability subject to
  change; verify with the publisher and, where relevant, a qualified UAE lawyer/surveyor.
- **Location privacy** — exact address & pin hidden unless the publisher opts in; public pins rounded (approximate);
  device location optional, rounded, never saved (consistent with PDPL minimisation).

## Privacy & data protection (UAE PDPL)

- **UAE Federal Decree-Law No. 45 of 2021 on the Protection of Personal Data (PDPL)**; aligned with the UAE Data
  Protection Framework and free-zone rules (DIFC/ADGM) where applicable.
- **`/privacy/`** policy: data collected, purposes, sharing, retention, security, **data-subject rights** (access,
  correction, deletion, objection, complaint to the UAE Data Office), cookies/sessions, contact.
- **`/terms/`** Terms of use: eligibility 18+, accounts, content rules, RERA/DLD, no-warranty, limitation, **UAE
  governing law / Dubai courts**, privacy link.
- **Account security:** CSRF, secure sessions, per-workspace sessions, password policy, **password reset**, audit
  log (`LogEntry`), superuser-only admin, HTTPS/HSTS/secure cookies in production; no advertising trackers.
- **Single-owner:** one operator; public registration creates **client** accounts only; no PII sharing for marketing.

## Accessibility (WCAG / UAE)

- Targets **WCAG 2.1 Level AA** (`ACCESSIBILITY_STANDARD`) + **UAE Federal Law No. 29 of 2006** on rights of persons
  with disabilities + UAE accessibility standards for digital services.
- Semantic HTML; landmarks; **skip link**; `lang`/`dir`; **ARIA**; labelled forms + required markers + error
  messages; **keyboard operability** + **visible focus**; **AA contrast**; alt text; `aria-live` status;
  **reduced-motion**; no colour-only meaning; minimum touch targets; `/accessibility/` statement.

## Responsiveness (all devices)

- Mobile-first Tailwind; responsive grids; `viewport-fit=cover`; **no horizontal overflow**; responsive tables;
  touch-friendly targets; responsive **Django admin**; print styles. Verified at phone (~390px), tablet, desktop
  and wide widths. `<meta name="viewport">` on every page; `max-width:100%` media; safe-area.

## Single owner + superadmin

- `python manage.py setup_admin --username you --email you@example.com` → **Website Admin + Superadmin**.
- `/admin/` Website Admin; `/django-admin/` Superadmin; **give reviews** `/reviews/give/`; moderation `/reviews/manage/`.
- Public `/client/accounts/register/` → **CLIENT** only; `+971` phone; `/accounts/password-reset/`.

## Branding / theming

Professional **Emirates-Navy + Dubai-Gold**; `tailwind.config.js`; `static/src/input.css`; `static/css/admin-theme.css`;
`npm run css:build`. Branding (name/logo/contact) in **Website settings** (`SiteSettings`).

## Keys / legal names

`RERA_DISCLAIMER`, `DLD_REGISTRATION_NOTE`, `DLD_FEE_NOTE`, `REGULATOR_NAME`, `REGULATOR_URL`,
`PRIVACY_LAW_NAME`, `ACCESSIBILITY_STANDARD`, `LEGAL_CONTACT_EMAIL`, `UAE_CALLING_CODE`, `CURRENCY_*`,
`PLATFORM_*`. Legal pages `/terms`, `/privacy`, `/accessibility`, `/rera-disclaimer`.
