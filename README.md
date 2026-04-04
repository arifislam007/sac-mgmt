# Sombhabona Sponsor a Child (Docker First)

This project is built to run fully in Docker and does not require running Python directly on the host.

## Run (Development)

```bash
docker compose up --build
```

Then open:
- App: http://localhost:8000
- Nginx proxy: http://localhost

## Initial Admin User

After containers start, create a superuser:

```bash
docker compose exec web python manage.py createsuperuser
```

## Useful Commands

```bash
docker compose down
docker compose logs -f web
docker compose exec web python manage.py makemigrations
docker compose exec web python manage.py migrate
```

## Production Compose

```bash
docker compose -f docker-compose.prod.yml up --build -d
```

Set these environment variables before running production compose:

```env
ALLOWED_HOSTS=202.59.209.153,localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://202.59.209.153:8080,http://localhost,http://127.0.0.1
```

Notes:
- Each CSRF trusted origin must include the scheme (`http://` or `https://`).
- If your public URL is served over HTTPS, include the HTTPS origin too.
