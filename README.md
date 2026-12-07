# WebTrace — Website History, Inner-Page Archive & Live Change Intelligence Platform

**Tagline:** *Explore the Evolution of the Web.*

WebTrace is a full-stack website-history and change-intelligence platform built with **React (JavaScript/JSX)**, **Django REST Framework**, **PostgreSQL**, **Playwright**, **Celery + Redis**, and **Gemini AI**.

---

## Core Architecture

- **Frontend (`frontend/`)**: React 18, JavaScript & JSX only, Vite, Tailwind CSS, Lucide React, Recharts, Framer Motion, React Router DOM, Axios.
- **Backend (`backend/`)**: Python, Django 5, Django REST Framework, SimpleJWT, PostgreSQL, Playwright, ReportLab, Google GenAI SDK (`google-genai`), Celery + Redis + `django-celery-beat`.
- **Website Intelligence Suite**:
  - **Archives & History**: Wayback Machine CDX, Arquivo.pt, Common Crawl Index & WARC preview, same-origin sanitized replay proxy (`/api/snapshots/<id>/replay/`), and DB-cached fast search.
  - **Performance & Core Web Vitals**: Google PageSpeed Insights v5 (Mobile/Desktop Lab Data), Chrome UX Report (CrUX Field Data), and Playwright Network Waterfall.
  - **SEO & GEO/AEO**: On-page/technical SEO, JSON-LD structured data, `llms.txt`, and AI crawler readiness.
  - **Security, Tech Stack & Infrastructure**: HTTP security headers, TLS certificates, cookies, SPF/DMARC/MX, DNS, RDAP, and technology detection.
  - **Accessibility, Crawler & Mobile**: WCAG-referenced DOM checks, `robots.txt`-respecting internal crawler, and Playwright Desktop vs. Mobile responsiveness checks.
  - **AI & Exports**: Grounded Gemini AI Website Intelligence reports and PDF/JSON/CSV exports.
- **Security**: SSRF validation (`security/url_security_service.py`) blocking localhost, private IPv4/IPv6, link-local, cloud metadata IPs, embedded credentials, and unsafe redirects, plus sandboxed `<iframe>` snapshot rendering.

---

## Setup Instructions

### 1. Prerequisites
- Python 3.11+
- Node.js 20+ & npm
- PostgreSQL 15+ (running on `127.0.0.1:5432`, database `webtrace`)
- Redis (or Memurai on Windows) running on `127.0.0.1:6379`

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
# Edit .env with your PostgreSQL credentials and GEMINI_API_KEY
python manage.py migrate
python manage.py runserver
```

### 3. Background Workers (Celery & Celery Beat)
Run in separate terminals from `backend/` with the virtual environment activated:
```bash
celery -A config worker -l info
celery -A config beat -l info
```

### 4. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api` and `/media` to `http://127.0.0.1:8000`.

---

## Running Tests
```bash
cd backend
python manage.py test security websites
```
