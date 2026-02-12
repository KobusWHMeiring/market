# Phase 5 Implementation Plan: Deployment Readiness

**Date:** 2026-02-12
**Status:** Draft (Ready for Review)
**Estimated Duration:** Day 9

## Overview
Prepare the project for production on a Linux VPS with Nginx/Gunicorn, Redis/Celery, and PostgreSQL. Replace local SQLite usage with Postgres, and move all secrets into environment variables.

## Implementation Steps

### Step 1: Production Dependencies
- Add production packages:
  - `gunicorn`
  - `psycopg2-binary`
  - `django-environ`
  - `redis`
- Freeze dependencies to `requirements.txt`.

### Step 2: Settings Refactor for Env Vars
- Replace ad-hoc `.env` usage with `django-environ`.
- Ensure the following are loaded from the environment:
  - `SECRET_KEY`
  - `DEBUG`
  - `ALLOWED_HOSTS`
  - `DATABASE_URL`
- Keep sane defaults for local dev where appropriate.

### Step 3: Migrate to PostgreSQL
- Configure `DATABASES` to use `env.db()`.
- Provide a migration path:
  - Create a Postgres DB and user on the VPS.
  - Use `DATABASE_URL` locally to test migrations.
  - Run `python manage.py migrate`.
  NOTE Permissioning: -- 1. Create the stuff
CREATE DATABASE app2_db;
CREATE USER app2_user WITH PASSWORD 'your_password';

-- 2. Move INTO the new database (CRITICAL)
\c app2_db

-- 3. Grant the internal permissions
GRANT ALL ON SCHEMA public TO app2_user;
ALTER DATABASE app2_db OWNER TO app2_user;
- Plan data transfer if sample data exists in SQLite (optional).

### Step 4: Static + Media Handling
- Ensure `STATIC_ROOT` is set for `collectstatic`.
- Confirm `MEDIA_ROOT` and `/media/` are served by Nginx.
- Add `/staticfiles` to `.gitignore`.

### Step 5: Celery/Redis Configuration
- Move broker URLs to env vars:
  - `CELERY_BROKER_URL` (default `redis://localhost:6379/1`)
  - `CELERY_RESULT_BACKEND` (default `redis://localhost:6379/1`)
- Validate `celery.py` file exists in the project package.

### Step 6: Server Setup (VPS)
- Provision Ubuntu VPS.
- Install system packages: `python`, `postgresql`, `redis`, `nginx`.
- Configure Gunicorn systemd service.
- Configure Celery worker + beat services.
- Configure Nginx reverse proxy + static/media locations.

### Step 7: Backups
- Add rsync-based backup for `/media/`.
- Add a daily DB backup job (pg_dump).

## Success Criteria
- App boots via Gunicorn on the VPS.
- Postgres DB is used in production.
- Celery tasks run on Redis without errors.
- Static and media assets are served by Nginx.
- Backups run on schedule.

## Files to Create/Modify
```
requirements.txt
sedgefield_farm/settings.py
sedgefield_farm/celery.py
.gitignore
```

## Notes
- For local testing, use `DATABASE_URL=postgres://...` and run migrations before deploy.
- Keep `DEBUG=False` in production and set `ALLOWED_HOSTS` explicitly.
