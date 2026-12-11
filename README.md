# Muleta Sisay - Full-Stack Developer Portfolio

[![React](https://img.shields.io/badge/React-18.3-10b981?style=flat-square&logo=react)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-6.4-646cff?style=flat-square&logo=vite)](https://vitejs.dev/)
[![Django](https://img.shields.io/badge/Django-5.1-092e20?style=flat-square&logo=django)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.17-ff1709?style=flat-square)](https://www.django-rest-framework.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-336791?style=flat-square&logo=postgresql)](https://neon.tech/)

---

## 1. Professional Introduction

A full-stack personal developer portfolio engineered for **Muleta Sisay** (BSc in Computer Science, Haramaya University). Built with a decoupled **React + Vite** frontend and a **Django REST Framework** backend backed by **PostgreSQL**, **Cloudinary** persistent media storage, and **Resend** HTTP email delivery.

The application is designed around reliability and content maintainability: every public portfolio section (Profile, Projects, Skills, Experience, Education) is dynamically managed via an enhanced Django Admin portal while keeping a verified local fallback state on the frontend so the site remains functional even when free-tier backend services cold-start.

---

## 2. Project Overview

This repository is structured as a clean monorepo containing two decoupled applications:

- **`frontend/`** — A responsive Single Page Application built with React 18, Vite 6, Tailwind CSS 3, Framer Motion, and Axios. It hydrates content from `/api/v1/` in a single concurrent bundle with a 5-minute in-memory TTL cache and graceful fallback handling.
- **`backend/`** — A production-hardened Django 5.1 + Django REST Framework API providing read-only public content endpoints, a security-focused contact submission endpoint (`POST /api/v1/contact/`), a customized Django Admin content management dashboard, Cloudinary media persistence, and Resend/SMTP email notifications.

---

## 3. Features

### Frontend

- **Dynamic API Hydration with Resilient Fallback:** `PortfolioContext` fetches Profile, Projects, Skill Categories, Experience, and Education concurrently via `Promise.allSettled`, normalizing snake_case payloads into component-safe models.
- **Interactive Filtering & Navigation:**
  - Responsive sticky navbar with scroll-spy active tab tracking and mobile drawer (switches to full desktop layout at `900px`).
  - Dark/Light theme switcher via `ThemeContext`.
  - Filterable Skills matrix grouped by category without fabricated proficiency percentages.
  - Experience & Education interactive timeline (`Experience`, `Academic`, `All`).
- **Validated Contact Portal:** Client-side validation aligned with backend constraints, honeypot bot trap (`website_url_hp`), per-field server validation error mapping, HTTP `429` rate-limit handling, and a `45s` POST timeout to tolerate free-tier cold starts.

### Backend

- **Versioned REST API (`/api/v1/`):** Standardized JSON response envelope (`success`, `data`, `error`, `meta`) across all endpoints and custom DRF exception handling.
- **Secure Contact Pipeline (`POST /api/v1/contact/`):** Input length limits, Unicode NFC normalization, control-character & email header-injection stripping, RFC 5321 email checks, honeypot filtering, per-IP rate limiting (`5/hour`), database persistence before email dispatch, and non-blocking email error handling.
- **Dual Email Transport:** Uses `django-anymail[resend]` (HTTPS API, Render free-tier compatible) when `RESEND_API_KEY` is present, with automatic fallback to Django SMTP when unset (and console output in local development).
- **Persistent Media via Cloudinary:** Custom Django 5.1 `CloudinaryMediaStorage` backend routing images to `resource_type='image'` (with `f_auto,q_auto` CDN optimization) and documents/PDFs to `resource_type='raw'`.
- **Customized Django Admin (`/admin/`):** Summary dashboard metrics (`portfolio_admin_tags`), inline `ProjectMetric` editing, image thumbnails & previews, resume download links, 1-click publish/feature toggles, and bulk contact read/unread actions.

---

## 4. Technology Stack

| Layer               | Technologies                                                                                                                          |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| **Frontend**        | React 18.3, Vite 6.4, Tailwind CSS 3.4, Framer Motion 11.5, React Router DOM 6.26, Axios 1.7, Lucide React                            |
| **Backend**         | Python 3.13, Django 5.1, Django REST Framework 3.17, `django-cors-headers`, `django-environ`, `dj-database-url`, Gunicorn, WhiteNoise |
| **Database**        | PostgreSQL via Neon (`psycopg2-binary`) in production; SQLite fallback for local development                                          |
| **Media & Email**   | Cloudinary (`cloudinary>=1.41.0`), Resend via `django-anymail[resend]>=12.0` (with SMTP fallback)                                     |
| **Hosting Targets** | Cloudflare Pages (Frontend), Render Free Web Service (Backend), Neon Serverless Postgres (Database)                                   |

---

## 5. Architecture

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                          Visitor Browser                                │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ HTTPS
                                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│               Cloudflare Pages (React + Vite Static SPA)                │
│  • CDN edge assets + security _headers + SPA catch-all routing          │
│  • Axios client (VITE_API_BASE_URL) + 5-min in-memory response cache    │
│  • Verified static archive fallback if backend is sleeping/offline      │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ HTTPS + Strict CORS (JSON /api/v1/)
                                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│              Render Web Service (Gunicorn + Django 5.1 + DRF)           │
│  • WhiteNoise static files (/admin/)                                    │
│  • Read-only public endpoints + POST /api/v1/contact/ (5/hour throttle) │
│  • /api/v1/health/ readiness probe (DB connectivity check)              │
└──────────┬──────────────────────────────┬──────────────────┬────────────┘
           │ SSL (psycopg2)               │ HTTPS API        │ HTTPS API
           ▼                              ▼                  ▼
┌──────────────────────┐    ┌──────────────────────┐   ┌──────────────────┐
│  Neon PostgreSQL     │    │  Cloudinary CDN      │   │  Resend (Anymail)│
│  • Pooled + SSL      │    │  • Profile avatar    │   │  • HTML + Text   │
│  • conn_health_checks│    │  • Project images    │   │    contact alerts│
│  • Scales to zero    │    │  • Resume PDF (raw)  │   │  • SMTP fallback │
└──────────────────────┘    └──────────────────────┘   └──────────────────┘
```

## 6. Frontend Setup (Local Development)

**Prerequisites:** Node.js `>= 18` (tested on Node `v24`) and npm.

```bash
# 1. Navigate to the frontend directory
cd frontend

# 2. Install dependencies
npm install

# 3. Create your local environment file
cp .env.example .env
# (On Windows PowerShell: Copy-Item .env.example .env)

# 4. Start the Vite development server (http://localhost:5173)
npm run dev
```

To build and preview the production bundle locally:

```bash
npm run build
npm run preview
```

---

## 7. Backend Setup (Local Development)

**Prerequisites:** Python `3.13` (matches `backend/.python-version`).

```bash
# 1. Navigate to the backend directory
cd backend

# 2. Create and activate a virtual environment
python -m venv venv
# Linux / macOS:
source venv/bin/activate
# Windows PowerShell:
.\venv\Scripts\Activate.ps1

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Create your local environment file
cp .env.example .env
# (On Windows PowerShell: Copy-Item .env.example .env)

# 5. Apply database migrations (uses local db.sqlite3 if DATABASE_URL is empty)
python manage.py migrate

# 6. Create a Django Admin superuser
python manage.py createsuperuser

# 7. Start the development server (http://127.0.0.1:8000)
python manage.py runserver
```

Access Django Admin at `http://127.0.0.1:8000/admin/` and the DRF Browsable API at `http://127.0.0.1:8000/api/v1/`.

---

## 8. Environment Variables

Never commit `.env` files or real credentials. Use `.env.example` templates as a reference.

### Backend (`backend/.env` / Render Environment)

| Variable                     | Description                                                                  | Example / Default                                |
| ---------------------------- | ---------------------------------------------------------------------------- | ------------------------------------------------ |
| `SECRET_KEY`                 | Django cryptographic key (**required** in prod, `>= 32` chars, non-insecure) | `replace-with-50-char-random-secret`             |
| `DJANGO_SETTINGS_MODULE`     | Settings module (`development` or `production`)                              | `core_project.settings.development`              |
| `DEBUG`                      | Development flag (hardcoded `False` in `production.py`)                      | `True` (dev only)                                |
| `ALLOWED_HOSTS`              | Comma-separated permitted hostnames                                          | `localhost,127.0.0.1`                            |
| `CSRF_TRUSTED_ORIGINS`       | Comma-separated HTTPS origins for Admin forms                                | `https://your-api.onrender.com`                  |
| `CORS_ALLOWED_ORIGINS`       | Comma-separated frontend origins allowed via CORS                            | `http://localhost:5173`                          |
| `DATABASE_URL`               | PostgreSQL URI (`sslmode=require`); empty uses SQLite in dev                 | `postgresql://user:pass@host/db?sslmode=require` |
| `RESEND_API_KEY`             | Resend API key; enables `Anymail/Resend` HTTP mail in prod                   | _(leave empty for SMTP/console)_                 |
| `EMAIL_BACKEND`              | Mail backend override (console in dev, SMTP fallback in prod)                | `django.core.mail.backends.console.EmailBackend` |
| `EMAIL_HOST`                 | Fallback SMTP hostname                                                       | `smtp.gmail.com`                                 |
| `EMAIL_PORT`                 | Fallback SMTP port                                                           | `587`                                            |
| `EMAIL_USE_TLS`              | Enable TLS on fallback SMTP                                                  | `True`                                           |
| `EMAIL_HOST_USER`            | Fallback SMTP username                                                       | _(your SMTP user)_                               |
| `EMAIL_HOST_PASSWORD`        | Fallback SMTP app password                                                   | _(your SMTP app password)_                       |
| `DEFAULT_FROM_EMAIL`         | Sender address (`onboarding@resend.dev` default for Resend)                  | `Muleta Sisay Portfolio <onboarding@resend.dev>` |
| `CONTACT_NOTIFICATION_EMAIL` | Destination inbox for contact form notifications                             | `clickwithmuleta@gmail.com`                      |
| `CLOUDINARY_URL`             | Cloudinary connection URI (`USE_CLOUDINARY` auto-enables)                    | `cloudinary://key:secret@cloud_name`             |
| `CLOUDINARY_MEDIA_FOLDER`    | Asset folder prefix inside Cloudinary                                        | `muleta_portfolio`                               |
| `SECURE_SSL_REDIRECT`        | Redirect HTTP to HTTPS in prod (`/api/v1/health/` exempt)                    | `True`                                           |

### Frontend (`frontend/.env` / Cloudflare Pages Environment)

| Variable            | Description                                                    | Example                        |
| ------------------- | -------------------------------------------------------------- | ------------------------------ |
| `VITE_API_BASE_URL` | Base URL of the Django REST API (`/api/v1`, no trailing slash) | `http://localhost:8000/api/v1` |
| `VITE_APP_ENV`      | Runtime environment label                                      | `development`                  |

---

## 9. Database Configuration

### Local Development (SQLite Fallback)

When `DATABASE_URL` is empty in `backend/.env`, `core_project/settings/development.py` automatically uses `backend/db.sqlite3`.

### Production PostgreSQL (Neon)

`core_project/settings/production.py` requires `DATABASE_URL` and configures `dj-database-url` with:

- `ssl_require=True`
- `conn_max_age=600`
- `conn_health_checks=True` (automatically recovers connections after Neon's 5-minute scale-to-zero pause)
- `connect_timeout=10`

### Exporting Local Data & Restoring to Neon

To migrate portfolio records from local SQLite into a freshly migrated Neon database (using Django's UTF-8 `--output` flag):

```powershell
# 1. Export portfolio models from local SQLite
cd backend
.\venv\Scripts\Activate.ps1
python manage.py dumpdata portfolio --indent 2 --output portfolio_dump.json

# 2. Load into Neon PostgreSQL (session-only env var)
$env:DATABASE_URL="postgresql://USER:PASSWORD@ep-xxxx-pooler.REGION.aws.neon.tech/neondb?sslmode=require"
python manage.py migrate
python manage.py loaddata portfolio_dump.json
Remove-Item Env:DATABASE_URL
Remove-Item portfolio_dump.json
```

---

## 10. API Endpoints

All public portfolio routes are under `/api/v1/` and return a consistent JSON envelope:

```json
{
  "success": true,
  "data": {},
  "error": null,
  "meta": {
    "version": "v1",
    "timestamp": "2026-12-03T12:00:00+00:00"
  }
}
```

| Method | Endpoint                     | Access              | Description                                                                                     |
| ------ | ---------------------------- | ------------------- | ----------------------------------------------------------------------------------------------- |
| `GET`  | `/api/v1/health/`            | Public              | Service & database connectivity readiness probe (`200` healthy / `503` degraded)                |
| `GET`  | `/api/v1/profile/`           | Public (Read-Only)  | Active developer profile (`404` if none active)                                                 |
| `GET`  | `/api/v1/projects/`          | Public (Read-Only)  | Published projects ordered by `order` ASC (`?category=` filter supported)                       |
| `GET`  | `/api/v1/projects/featured/` | Public (Read-Only)  | Published projects with `is_featured=True`                                                      |
| `GET`  | `/api/v1/projects/{slug}/`   | Public (Read-Only)  | Full project detail (`detailed_description`, `highlights`, `metrics`, `technologies`)           |
| `GET`  | `/api/v1/skills/`            | Public (Read-Only)  | Flat skill list (`?flagship=true`, `?category=<slug>`)                                          |
| `GET`  | `/api/v1/skills/categories/` | Public (Read-Only)  | Skill categories with nested skills in a single request                                         |
| `GET`  | `/api/v1/skills/{slug}/`     | Public (Read-Only)  | Single skill detail                                                                             |
| `GET`  | `/api/v1/experience/`        | Public (Read-Only)  | Career experience milestones with parsed `responsibilities_list`                                |
| `GET`  | `/api/v1/education/`         | Public (Read-Only)  | Education milestones with parsed `curriculum_list`                                              |
| `POST` | `/api/v1/contact/`           | Public (Write-Only) | Validates, sanitizes, persists message (`201`), and triggers notification (`GET` returns `405`) |

### Sample Contact Request (`POST /api/v1/contact/`)

```json
{
  "name": "Gutu Geleta",
  "email": "gutu11@example.com",
  "subject": "Backend Engineering Role",
  "message": "Hello Muleta, I reviewed your portfolio and would like to discuss a software engineering opportunity."
}
```

---

## 11. Testing

### Backend Test Suite (`93` automated tests)

Covers Cloudinary storage & health check (`apps.core.tests`), REST API endpoints & unpublished project protection (`apps.portfolio.tests_api`), admin validations & performance (`apps.portfolio.tests_admin`), and contact validation, sanitization, throttling & Resend/SMTP dispatch (`apps.contact.tests`):

```bash
cd backend
python manage.py test core portfolio contact
```

### Production Security & Migration Checks

```bash
# Verify zero pending migrations
python manage.py makemigrations --check --dry-run

# Verify Django production deployment checks (requires prod env vars set)
python manage.py check --deploy --settings=core_project.settings.production
```

### API Smoke Script

```bash
python backend/scripts/test_api.py
```

### Frontend Normalizer Unit Tests (`8` unit tests) & Production Build

```bash
# Run service & adapter normalization tests
node frontend/scripts/test_services.js

# Verify production Vite bundle compiles cleanly
cd frontend
npm run build
```

---

## 12. Deployment

This project is pre-configured for free-tier cloud deployment across **Cloudflare Pages**, **Render**, and **Neon**.

### Database (Neon PostgreSQL)

1. Create a free Neon project and copy its pooled SSL connection string (`?sslmode=require`).

### Backend (Render Blueprint `render.yaml` included)

- **Root Directory:** `backend`
- **Build Command:** `./build.sh` (installs requirements, runs `collectstatic --no-input`, checks migrations, and runs `migrate --no-input`)
- **Start Command:**
  ```bash
  gunicorn core_project.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --threads 2 --timeout 60 --access-logfile - --error-logfile -
  ```
- **Health Check Path:** `/api/v1/health/`
- Configure required environment variables (`SECRET_KEY`, `DJANGO_SETTINGS_MODULE=core_project.settings.production`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `CORS_ALLOWED_ORIGINS`, `DATABASE_URL`, `CLOUDINARY_URL`, `RESEND_API_KEY`, `CONTACT_NOTIFICATION_EMAIL`).
- Create the production admin user in Render Shell:
  ```bash
  python manage.py createsuperuser
  ```
  _(Or use `python manage.py create_admin` with `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, and `DJANGO_SUPERUSER_PASSWORD` set.)_
- In **Cloudinary Settings → Security**, enable **"Allow delivery of PDF and ZIP files"** if serving uploaded resume PDFs directly from Cloudinary.

### Frontend (Cloudflare Pages)

- **Root Directory:** `frontend`
- **Build Command:** `npm run build`
- **Build Output Directory:** `dist`
- **Environment Variables:** Set `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api/v1` and `VITE_APP_ENV=production`.
- After the initial Cloudflare Pages deploy, set `CORS_ALLOWED_ORIGINS` in Render to your exact `https://<project>.pages.dev` URL (and custom domain if attached).

---

## 13. Project Structure

```text
.
├── .gitignore
├── render.yaml                             # Render Blueprint configuration
├── backend/
│   ├── .env.example                        # Backend environment template
│   ├── .python-version                     # Pinned Python 3.13.3 runtime
│   ├── Procfile                            # Gunicorn production start command
│   ├── build.sh                            # Render build, collectstatic & migrate script
│   ├── manage.py
│   ├── requirements.txt
│   ├── apps/
│   │   ├── core/                           # Health check, custom exceptions, Cloudinary storage, admin tags
│   │   ├── portfolio/                      # Profile, Skill, Project, Experience, Education models/API/Admin
│   │   └── contact/                        # Secure contact API, sanitization, throttling, Resend/SMTP mail
│   ├── core_project/
│   │   ├── settings/                       # base.py, development.py, production.py
│   │   ├── urls.py
│   │   ├── wsgi.py
│   │   └── asgi.py
│   ├── scripts/
│   │   └── test_api.py                     # API smoke test script
│   └── templates/
│       ├── admin/index.html                # Custom admin dashboard overview
│       └── contact/email_notification.html # HTML email template
└── frontend/
    ├── .env.example                        # Frontend environment template
    ├── index.html
    ├── package.json
    ├── postcss.config.js
    ├── tailwind.config.js
    ├── vite.config.js                      # Manual vendor chunking & ESBuild config
    ├── public/
    │   ├── My_Resume.pdf                   # Bundled resume fallback
    │   ├── _headers                        # Cloudflare Pages security & CDN cache headers
    │   ├── favicon.svg
    │   └── robots.txt
    ├── scripts/
    │   └── test_services.js                # Normalizer unit tests
    └── src/
        ├── App.jsx
        ├── main.jsx
        ├── index.css
        ├── components/
        │   ├── common/                     # ApiStatusBar, Badge, Button, EmptyState, ErrorBoundary, etc.
        │   └── layout/                     # Navbar, Footer, MainLayout
        ├── context/                        # PortfolioContext, ThemeContext
        ├── features/                       # hero, about, skills, projects, experience, contact
        ├── hooks/                          # usePortfolio, useScrollSpy
        ├── services/                       # apiClient.js, portfolioService.js
        └── utils/                          # motionVariants.js
```

---

## 14. Security Notes

- **Secret & Debug Enforcement:** `production.py` hardcodes `DEBUG = False` and raises `ImproperlyConfigured` at startup if `SECRET_KEY` is missing, shorter than 32 characters, or uses a `django-insecure-` prefix.
- **Strict Origin & Host Controls:** `CORS_ALLOW_ALL_ORIGINS = False` in production; `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS` must be explicitly configured.
- **HTTPS & Security Headers:** Enforces `SECURE_SSL_REDIRECT` (exempting `/api/v1/health/`), `SECURE_PROXY_SSL_HEADER`, HSTS (`31536000` seconds with preload), `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `X_FRAME_OPTIONS = 'DENY'`, and Cloudflare Pages `_headers`.
- **Contact Abuse Prevention:** Enforces `DATA_UPLOAD_MAX_MEMORY_SIZE` (`50 KB`), `AnonRateThrottle` (`120/min`), `ContactThrottle` (`5/hour` per IP), honeypot field detection, control-character & newline stripping against email header injection, and PII-safe logging.
- **Public Data Scoping:** Unpublished projects (`is_published=False`) and inactive profiles (`is_active=False`) are excluded at the queryset level; `GET /api/v1/contact/` is blocked (`405`).

---

## 15. Future Improvements

- Add dedicated individual project case-study route views (`/projects/:slug`) fetching `GET /api/v1/projects/{slug}/` on demand.
- Add automated GitHub Actions CI workflows to run Django tests, `check --deploy`, and Vite builds on every pull request.
- Verify a custom sending domain in Resend and attach a custom domain to Cloudflare Pages and Render.
- Add automated scheduled database backups beyond Neon's built-in point-in-time history window.

---

## 16. License

This project is licensed under the MIT License.
See the [LICENSE](https://opensource.org/licenses/MIT) file for details.
