# --- Stage 1: compile Tailwind CSS ---
FROM node:20-alpine AS css
WORKDIR /build
COPY package.json package-lock.json ./
RUN npm ci
COPY tailwind.config.js ./
COPY static/src ./static/src
COPY templates ./templates
COPY static/js ./static/js
COPY apps ./apps
RUN npx tailwindcss -i ./static/src/input.css -o ./static/css/output.css --minify

# --- Stage 2: application ---
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DJANGO_SETTINGS_MODULE=config.settings.prod
WORKDIR /app
COPY requirements/ requirements/
RUN pip install --no-cache-dir -r requirements/prod.txt
COPY . .
COPY --from=css /build/static/css/output.css static/css/output.css
RUN useradd -m app && mkdir -p /data /app/media /app/staticfiles && chown -R app /data /app/media /app/staticfiles
USER app
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py collectstatic --noinput && gunicorn config.wsgi -c deploy/gunicorn.conf.py"]
