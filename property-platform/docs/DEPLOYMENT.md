# Deployment

## Docker (recommended)
```bash
cp .env.example .env        # set DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS
docker compose up --build -d
docker compose exec web python manage.py createsuperuser
```
- `web` runs migrations, collects static files and starts gunicorn (SQLite stored in the `sqlite_data` volume).
- `nginx` serves `/media/` and proxies everything else. Put TLS in front (Caddy, Cloudflare, certbot) and
  forward `X-Forwarded-Proto`. HTTPS is required for production secure cookies.

## Without Docker
```bash
pip install -r requirements/prod.txt
export DJANGO_SETTINGS_MODULE=config.settings.prod DJANGO_SECRET_KEY=... DJANGO_ALLOWED_HOSTS=example.com
npm ci && npm run css:build
python manage.py migrate && python manage.py collectstatic --noinput
gunicorn config.wsgi -c deploy/gunicorn.conf.py
```

## Checklist
- [ ] Strong `DJANGO_SECRET_KEY`, correct hosts and CSRF origins
- [ ] HTTPS enabled (cookies are secure-only in production)
- [ ] Daily backup of `db.sqlite3` and `media/` (see `scripts/backup_db.sh`)
- [ ] SMTP settings so owners receive inquiry emails
- [ ] Provision the existing Owner account privately; public registration creates clients only
- [ ] Create the designated Django Superadmin with `createsuperuser`; only superusers can access `/superadmin/` and `/django-admin/`
- [ ] Optional: `ANTHROPIC_API_KEY` for AI search/description (works without it)
- [ ] Nominatim (address search in the owner form) is fine for light use; for heavy traffic use a paid geocoder or self-host

## Client and owner sessions

Client and owner workspaces share one origin at `/client/` and `/owner/`. Role-aware session middleware uses separate
session cookies so both accounts remain signed in in the same browser. Website administration is part of the Owner role;
there is no separate Website Admin account type. Superadmins use `/superadmin/` or `/django-admin/`.

For local Windows development, `tools/start-role-workspaces.ps1` starts one Django development server and opens the client
and owner paths in separate tabs. No additional DNS or host configuration is needed.
