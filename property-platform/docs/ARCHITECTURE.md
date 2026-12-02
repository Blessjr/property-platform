# Architecture

## Actors
| Role | Can do |
|------|--------|
| CLIENT | Browse/search properties, favorites, messages, sent inquiries, visit requests, applications, notifications, profile, contact listing owners, review the website |
| OWNER | Publish and manage own listings immediately, view inquiries on own listings and sent inquiries, manage viewings/applications, record completed transactions for own listings, and see own activity |
| WEBSITE_ADMIN | Manage platform listings, client accounts, all inquiries, support, operational activity, branding/contact details, and aggregate-only financial reports |
| SUPERADMIN | Django permissions and system configuration, Website Admin accounts, platform-wide records and detailed financial/audit reports |
| AI | Natural-language search, description writer, moderation flags (client chat model is reserved) |

## Layout
```
config/settings/{base,dev,prod,test}.py   environment-specific settings
apps/core            shared base model, form mixin, error views
apps/accounts        User(role), OwnerProfile, permission mixins, auth views
apps/listings        models/ (listing, image, favorite), services/ (search, publishing), forms, views
apps/social          SocialLink + contact URL builders + Review (client reviews; owner/admin can give reviews; moderation)
apps/inquiries       listing Inquiry and public ContactMessage workflows
apps/assistant       services/ (search_parser, description_writer, moderation, llm), prompts/
apps/messaging       Conversation/Message threads (client <-> listing owner), unread tracking, throttling
apps/appointments    viewing requests: requested -> confirmed/declined -> completed, overlap protection
apps/applications    light rental applications / purchase offers
apps/finance         owner-entered completed-deal records and role-scoped reports
apps/notifications   in-app notifications + email, navbar badges, price-drop alerts
apps/dashboard       client/ (overview), owner/ business administration
templates/           layouts/, components/, per-app pages, errors/
static/              src/ (Tailwind input), css/ (build), js/modules/ (filters, listing-form)
tests/               end-to-end flows;  apps/*/tests/ unit + integration tests
```

## Data model highlights
Categories: HOUSE, APARTMENT, COMMERCIAL, LAND, CAR, **SUV**, **MOTORCYCLE**, **CAR_SPARE_PARTS**, OTHER; types SALE / RENT. Four marketplace sections: real estate / vehicles / land / car spare parts. Category-specific `attributes`.
- One `Listing` table for every category; category-specific facts live in `attributes` (JSON): bedrooms, bathrooms, area_m2, year, mileage, brand, part_number, compatible_with, condition.
- Listings use written address, city, and region fields only.
- Public support requests are stored in the support queue, visible to PropertyHub owners.
- Completed-deal records snapshot the listing title, owner, transaction type and currency; listing deletion does not delete the financial record.
- `/client/`, `/owner/`, and `/admin/` use distinct same-origin sessions, allowing parallel sign-ins in one browser.
- Public sign-up creates clients only; the Owner account is provisioned privately and cannot be self-registered.
- `Listing.status`: DRAFT → PUBLISHED → CLOSED / ARCHIVED; Superadmin moderation can additionally use PENDING_REVIEW and REJECTED for exceptional cases.
- Owners can only manage their own listings and financial records. Website Admins manage platform listings and client accounts; only Superadmins can manage Website Admin privileges and Django/system settings.
- Financial reports use manual completed-deal records, not listing asking prices or payment gateway data. Website Admin reports hide individual records, commissions and expenses.

## United Arab Emirates / Dubai localisation

- **Currency:** default `AED` (United Arab Emirates Dirham); free-text 3-letter code, totals grouped, never converted. `DEFAULT_CURRENCY`.
- **Country:** default `AE`; ISO-3166-1 list; phone **+971** (`phonenumbers`, region `AE`).
- **Time zone:** `Asia/Dubai`; UTC stored (`USE_TZ`); browser-local display.
- **Language:** English + **Arabic** with RTL (`dir="rtl"`); `LocaleMiddleware`; pure-Python `.po`?`.mo` (`tools/msgfmt.py`).
- **Regulation:** Dubai Land Department (DLD) + Real Estate Regulatory Agency (RERA) notices; RERA disclaimer on every listing; `/terms`, `/privacy` (UAE PDPL No. 45 of 2021), `/accessibility`, `/rera-disclaimer`.
- **Accessibility:** WCAG 2.1 AA + UAE accessibility; UAE Federal Law No. 29 of 2006.
- **Responsive:** all breakpoints; no horizontal overflow; touch targets; responsive admin.

## Single-owner mode

One platform owner operates the site as Website Admin + Superadmin (`python manage.py setup_admin`). Public registration creates clients only. Owner role + admin can still manage listings.

## Security notes
- CSRF on every POST; state-changing actions are POST-only.
- Object-level checks: clients see their own sent inquiries and records; Owners are scoped to their own listings and finances; Website Admins receive operational/aggregate access; Superadmins retain platform-wide administration.
- Uploads validated as real images, max 10 files × 5 MB.
- `prod.py` refuses to start without `DJANGO_SECRET_KEY`; HTTPS redirect, secure cookies and HSTS on by default.
- LLM output is sanitised against an allow-list before use.

## Roadmap
1. Saved searches + alerts when a new listing matches
2. Optional document upload for applications (only with a privacy review)
3. Expand Arabic coverage (`locale/ar`) across app pages
4. Postgres + PostGIS if volume grows (see ADR 0001)
