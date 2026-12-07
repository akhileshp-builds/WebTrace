# WebTrace Backend Architecture & Technical Reference

Comprehensive technical documentation for the **WebTrace** backend (`backend/`), grounded in the actual Django applications, PostgreSQL models, Celery tasks, security services, and REST endpoints in this repository.

---

## 1. System Overview & Tech Stack

| Layer | Technology / Package | Exact Role in WebTrace |
| :--- | :--- | :--- |
| **Language & Runtime** | Python 3.14+ | Primary backend runtime |
| **Web Framework** | Django (`>=5.1,<6.0`) | ORM, migrations, media storage, WSGI/ASGI entrypoints |
| **REST API** | Django REST Framework (`>=3.15`) | Serializers, generic/API views, pagination, throttling, exception handling |
| **Authentication** | `djangorestframework-simplejwt` (`>=5.3`) + `token_blacklist` | Stateless JWT access/refresh tokens (`12h` access, `7d` refresh, rotation + blacklisting) |
| **Primary Database** | PostgreSQL (`psycopg[binary]>=3.2`) | Relational persistence for websites, tracked paths, snapshots, comparisons, monitoring, and notifications |
| **Task Queue & Scheduler** | Celery (`>=5.4`) + Redis (`>=5.0`) + `django-celery-beat` (`>=2.7`) | Asynchronous monitoring checks and 1-minute Celery Beat dispatcher (`dispatch_due_monitors`) |
| **Headless Browser** | Playwright for Python (`>=1.48`, Chromium) | Full-page PNG screenshot capture, DOM rendering, and route-guarded egress |
| **HTML, Image & PDF Processing** | `beautifulsoup4`, `lxml`, `Pillow`, `reportlab` | DOM/text/metadata extraction, pixel-level visual diffing (`ImageChops`), and PDF report generation |
| **AI & Performance APIs** | `google-genai` (`gemini-2.5-flash`), Google PageSpeed Insights v5, CrUX API | Grounded intelligence reports, Lighthouse Lab Data, and real-user Field Data |
| **External Archive APIs** | Wayback Machine CDX, Arquivo.pt `textsearch`, Common Crawl Index & S3 WARC | Multi-source historical discovery and WARC byte-range HTML previews |

---

## 2. Backend Folder & File Structure

```text
backend/
├── .env.example
├── manage.py
├── requirements.txt
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── celery.py
│   ├── exceptions.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── security/
│   ├── __init__.py
│   ├── apps.py
│   ├── tests.py
│   └── url_security_service.py
├── accounts/
│   ├── __init__.py
│   ├── apps.py
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── urls.py
│   └── views.py
├── websites/
│   ├── __init__.py
│   ├── apps.py
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── services.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── archives/
│   ├── __init__.py
│   ├── apps.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── archive_service.py
│   │   ├── arquivo_service.py
│   │   ├── commoncrawl_service.py
│   │   └── wayback_service.py
│   ├── urls.py
│   └── views.py
├── snapshots/
│   ├── __init__.py
│   ├── apps.py
│   ├── capture_service.py
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── urls.py
│   └── views.py
├── comparisons/
│   ├── __init__.py
│   ├── apps.py
│   ├── gemini_service.py
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── services.py
│   ├── urls.py
│   └── views.py
├── performance/               # PageSpeed v5, CrUX Field Data, Playwright Network Waterfall
├── seo/                       # On-page/Technical SEO, JSON-LD, GEO/AEO readiness
├── technology/                # Tech stack detection, DNS (dns.google), RDAP & TLS
├── accessibility/             # Automated DOM WCAG checks
├── crawler/                   # robots.txt-respecting crawler & Desktop/Mobile Playwright checks
├── reports/                   # Unified intelligence aggregation, Gemini AI reports, PDF/JSON/CSV export
├── monitoring/
│   ├── __init__.py
│   ├── apps.py
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── services.py
│   ├── tasks.py
│   ├── urls.py
│   └── views.py
├── notifications/
│   ├── __init__.py
│   ├── apps.py
│   ├── migrations/
│   ├── models.py
│   ├── serializers.py
│   ├── urls.py
│   └── views.py
└── analytics/
    ├── __init__.py
    ├── apps.py
    ├── urls.py
    └── views.py
```

### File Definitions

- **`manage.py`**: Django CLI administrative entrypoint (`DJANGO_SETTINGS_MODULE=config.settings`).
- **`requirements.txt`**: Python dependency manifest.
- **`.env.example`**: Template for all backend environment variables (Django, PostgreSQL, Redis/Celery, Gemini, media storage, CORS, Playwright).
- **`config/settings.py`**: Loads `.env`, configures PostgreSQL, JWT, CORS, DRF throttling/pagination, Celery Beat, media storage (`MEDIA_ROOT`), and security headers (`X_FRAME_OPTIONS = 'SAMEORIGIN'`).
- **`config/celery.py`**: Initializes the `webtrace` Celery app, autodiscovers tasks, and schedules `monitoring.tasks.dispatch_due_monitors` every minute via `crontab(minute='*')`.
- **`config/exceptions.py`**: `custom_exception_handler` normalizing DRF/server exceptions into `{error, message, details, status_code}`.
- **`config/urls.py`**: Root URL router mounting `/api/health/`, `/admin/`, all 8 API app routers, and local `MEDIA_URL` serving in `DEBUG` mode.
- **`security/url_security_service.py`**: SSRF protection, DNS resolution/IP validation, URL normalization (`normalize_user_url`), and redirect-revalidating HTTP client (`safe_http_get`).
- **`security/tests.py`**: Unit tests verifying SSRF rejection (localhost, private IPv4/IPv6, link-local, metadata endpoints) and domain/inner-page normalization.
- **`accounts/`**: `UserProfile` model, JWT `RegisterView`, `LoginView`, `LogoutView` (token blacklisting), `ProfileView`, `PasswordChangeView`, and `PasswordResetRequestView`.
- **`websites/models.py`**: `Website`, `TrackedPath`, `SearchHistory`, `FavoriteWebsite`, and `CompetitorGroup`.
- **`websites/services.py`**: `search_and_sync_website` and `discover_inner_pages` (concurrent Wayback/Arquivo/CommonCrawl/`robots.txt`/`sitemap.xml`/live link discovery).
- **`websites/views.py` & `tests.py`**: REST endpoints for website search, inner-page discovery, page history, capture triggers, favorites, competitor groups, and API integration tests.
- **`archives/services/wayback_service.py`**: Wayback Machine CDX queries (`search_wayback_snapshots`, `discover_wayback_urls`).
- **`archives/services/arquivo_service.py`**: Arquivo.pt `textsearch` queries (`search_arquivo_snapshots`, `discover_arquivo_urls`).
- **`archives/services/commoncrawl_service.py`**: Common Crawl `collinfo.json` index caching, CDX queries (`search_commoncrawl_snapshots`, `discover_commoncrawl_urls`), and HTTP Range WARC decompression (`fetch_warc_record_preview`).
- **`archives/services/archive_service.py`**: `query_all_archive_providers` (3-worker thread pool with isolated per-provider error handling), `get_external_archive_links` (`archive.today`, `archive.ph`), and `persist_archive_snapshots`.
- **`snapshots/models.py`**: `Snapshot` and `SavedSnapshot` models.
- **`snapshots/capture_service.py`**: `capture_page_snapshot` (Playwright Chromium capture with `page.route` SSRF guard and HTTP fallback), `extract_html_intelligence`, and `check_live_url_metadata`.
- **`snapshots/views.py`**: Snapshot detail, metadata, viewer navigation (prev/next), CSP-sandboxed HTML serving (`SnapshotHtmlContentView`), same-origin sanitized archive replay proxy (`SnapshotReplayView` with `loading="lazy"` image injection and `9s` upstream timeout), and saved snapshot toggling.
- **`performance/`, `seo/`, `technology/`, `accessibility/`, `crawler/`, `reports/`**: Full Website Intelligence suite providing `PerformanceReport`, `SEOReport` (including GEO/AEO), `TechnologyProfile` (with DNS/RDAP/TLS), `SecurityReport`, `AccessibilityReport`, `CrawlJob`, `MobileCheckReport`, and `IntelligenceReport` (with ReportLab PDF, JSON, and CSV export).
- **`comparisons/models.py`**: `Comparison` and `ChangeLog` models.
- **`comparisons/services.py`**: `compute_snapshot_diff` (textual `difflib`, DOM/heading/nav/link/image deltas, and Pillow `ImageChops` pixel diff).
- **`comparisons/gemini_service.py`**: `generate_gemini_change_report` calling Gemini API server-side with strict grounding prompts.
- **`monitoring/models.py`**: `MonitoringConfiguration` model.
- **`monitoring/services.py`**: `compute_next_check_at` and `run_monitoring_check` (capture → diff → `ChangeLog` → optional Gemini report → `Notification`).
- **`monitoring/tasks.py`**: Celery tasks `dispatch_due_monitors` and `execute_monitor_task`.
- **`notifications/`**: `Notification` model and read/mark-all-read endpoints.
- **`analytics/views.py`**: PostgreSQL aggregation queries (`TruncYear`, `TruncMonth`, `Count`) for `WebsiteAnalyticsView` and `UserDashboardAnalyticsView`.

---

## 3. Database Schema & Data Models

All models use PostgreSQL (`django.db.backends.postgresql`). Large binary/HTML artifacts are stored in Django media storage (`MEDIA_ROOT`) rather than PostgreSQL columns.

### `accounts.UserProfile`
| Column | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary Key |
| `user_id` | `OneToOneField(auth.User)` | `CASCADE` |
| `organization` | `CharField(150)` | Optional |
| `default_monitoring_frequency` | `CharField(20)` | Default `'daily'` |
| `email_notifications_enabled` | `BooleanField` | Default `True` |
| `in_app_notifications_enabled` | `BooleanField` | Default `True` |
| `created_at` / `updated_at` | `DateTimeField` | Auto timestamps |

### `websites.Website`
| Column | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary Key |
| `owner_id` | `ForeignKey(auth.User)` | Nullable, `SET_NULL` |
| `domain` | `CharField(255)` | Resolved host |
| `normalized_domain` | `CharField(255)` | `unique=True`, `db_index=True` |
| `original_url` | `URLField(2048)` | Root URL |
| `title` | `CharField(500)` | Extracted homepage title |
| `favicon_url` | `URLField(2048)` | Favicon path |
| `live_status_code` | `IntegerField` | Nullable; last live HTTP status |
| `live_checked_at` | `DateTimeField` | Nullable |
| `created_at` / `updated_at` | `DateTimeField` | Auto timestamps |

- **Indexes**: `(normalized_domain)`, `(owner, -updated_at)`.

### `websites.TrackedPath`
| Column | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary Key |
| `website_id` | `ForeignKey(Website)` | `CASCADE`, `related_name='tracked_paths'` |
| `path` | `CharField(1500)` | Normalized route (e.g. `/`, `/pricing`) |
| `normalized_url` | `URLField(2048)` | `db_index=True` |
| `page_title` | `CharField(500)` | Optional |
| `discovery_source` | `CharField(32)` | `user_search`, `wayback`, `arquivo`, `commoncrawl`, `sitemap`, `robots`, `playwright` |
| `is_homepage` | `BooleanField` | `db_index=True` |
| `is_monitored` | `BooleanField` | `db_index=True` |
| `first_discovered_at` / `created_at` | `DateTimeField` | Auto timestamps |
| `last_checked_at` | `DateTimeField` | Nullable |

- **Constraints & Indexes**: `unique_together = ('website', 'path')`; indexes on `(website, is_homepage)` and `(website, is_monitored)`.

### `websites.SearchHistory`, `FavoriteWebsite`, `CompetitorGroup`
- **`SearchHistory`**: `user` (nullable `CASCADE`), `query`, `normalized_url`, `website` (`SET_NULL`), `tracked_path` (`SET_NULL`), `created_at`.
- **`FavoriteWebsite`**: `user` (`CASCADE`), `website` (`CASCADE`), `unique_together = ('user', 'website')`.
- **`CompetitorGroup`**: `user` (`CASCADE`), `name`, `description`, `websites` (`ManyToManyField(Website)`).

### `snapshots.Snapshot`
| Column | Type | Constraints / Notes |
| :--- | :--- | :--- |
| `id` | `BigAutoField` | Primary Key |
| `website_id` | `ForeignKey(Website)` | `CASCADE` |
| `tracked_path_id` | `ForeignKey(TrackedPath)` | `CASCADE` |
| `provider` | `CharField(32)` | `wayback`, `arquivo`, `commoncrawl`, `webtrace` (`db_index=True`) |
| `snapshot_type` | `CharField(32)` | `historical_archive`, `webtrace_capture`, `current_live` (`db_index=True`) |
| `original_url` / `normalized_url` / `archived_url` | `URLField(2048)` | Source and external replay/WARC URLs |
| `captured_at` | `DateTimeField` | `db_index=True` |
| `capture_date` | `DateField` | `db_index=True` |
| `timestamp` | `CharField(32)` | 14-digit UTC timestamp string (`db_index=True`) |
| `status_code` | `IntegerField` | Nullable HTTP status |
| `mime_type` / `digest` | `CharField(128)` | Content type and SHA-256/provider digest |
| `screenshot` | `FileField` | Stored in `media/screenshots/%Y/%m/` |
| `html_file` | `FileField` | Stored in `media/html_snapshots/%Y/%m/` |
| `extracted_text` | `TextField` | Normalized visible text (up to 150 KB) |
| `page_metadata` | `JSONField` | Headings, nav links, links, images, `dom_summary`, or `raw_provider_metadata` |
| `availability_status` | `CharField(32)` | `available`, `partially_available`, `metadata_only`, `unavailable` |
| `capture_status` | `CharField(32)` | `success`, `partial`, `failed`, `blocked` |
| `failure_reason` | `TextField` | Diagnostic message when partial/blocked/failed |
| `previous_snapshot_id` | `ForeignKey('self')` | Nullable `SET_NULL` |
| `created_by_id` | `ForeignKey(auth.User)` | Nullable `SET_NULL` |

- **Indexes**: `(tracked_path, -captured_at)`, `(website, provider, -captured_at)`, `(tracked_path, capture_date)`, `(provider, timestamp, tracked_path)`.
- **Provenance Separation**: External historical records (`provider` in `wayback|arquivo|commoncrawl`, `snapshot_type='historical_archive'`) are strictly separated from WebTrace-owned captures (`provider='webtrace'`, `snapshot_type='webtrace_capture'|'current_live'`), and Common Crawl records are explicitly marked `availability_status='metadata_only'`.
- **Immutability**: Captures always create new `Snapshot` rows linked via `previous_snapshot` and never overwrite prior captures.

### `snapshots.SavedSnapshot`
- `user` (`CASCADE`), `snapshot` (`CASCADE`), `notes`, `created_at`, `unique_together = ('user', 'snapshot')`.

### `monitoring.MonitoringConfiguration`
- `user` (`CASCADE`), `website` (`CASCADE`), `tracked_path` (`CASCADE`), `frequency` (`hourly|daily|weekly|custom`), `custom_interval` (minutes), `is_active`, `ai_analysis_enabled`, `notify_on_change`, `notify_on_failure`, `last_checked_at`, `next_check_at` (`db_index=True`), `last_status`, `consecutive_failures`.
- **Constraints & Indexes**: `unique_together = ('user', 'tracked_path')`; indexes on `(is_active, next_check_at)` and `(user, is_active)`.

### `comparisons.Comparison` & `comparisons.ChangeLog`
- **`Comparison`**: `user` (nullable `CASCADE`), `snapshot_a` (`CASCADE`), `snapshot_b` (`CASCADE`), `comparison_type` (`side_by_side|slider|diff`), `diff_result` (`JSONField`), `generated_report` (`JSONField`), `is_saved`, `created_at`.
- **`ChangeLog`**: `website` (`CASCADE`), `tracked_path` (`CASCADE`), `previous_snapshot` (`SET_NULL`), `current_snapshot` (`CASCADE`), `change_type` (`content|design|structure|major_redesign|minor_update|initial`), `change_summary`, `change_percentage`, `diff_details` (`JSONField`), `ai_report` (`JSONField`), `detected_at` (`db_index=True`).

### `notifications.Notification`
- `user` (`CASCADE`), `notification_type`, `title`, `message`, `related_website` (`SET_NULL`), `related_snapshot` (`SET_NULL`), `link_url`, `is_read`, `created_at`.
- **Index**: `(user, is_read, -created_at)`.

---

## 4. Core API Endpoints & Services

### Auth (`/api/auth/`)
| Method | Route | Payload / Response Summary | Underlying View / Service |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register/` | `{username, email, password, password_confirm}` → `{user, access, refresh}` | `RegisterView` |
| `POST` | `/api/auth/login/` | `{username|email, password}` → `{user, access, refresh}` | `LoginView` |
| `POST` | `/api/auth/logout/` | `{refresh}` → blacklists refresh token | `LogoutView` |
| `POST` | `/api/auth/token/refresh/` | `{refresh}` → `{access, refresh}` | `TokenRefreshView` |
| `GET/PATCH` | `/api/auth/profile/` | Read/update `User` and `UserProfile` preferences | `ProfileView` |
| `POST` | `/api/auth/password-change/` | `{current_password, new_password}` | `PasswordChangeView` |
| `POST` | `/api/auth/password-reset/` | `{email}` → generic reset response | `PasswordResetRequestView` |

### Websites & Inner-Page Discovery (`/api/websites/`)
| Method | Route | Payload / Response Summary | Underlying View / Service |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/websites/search/` | `{url}` → `{website, selected_path, live_info, provider_statuses, external_links, snapshots, pages}` | `WebsiteSearchView` → `search_and_sync_website` |
| `GET` | `/api/websites/` | List websites (`?mine=true` filters by owner/monitors/favorites) | `WebsiteListView` |
| `GET/DELETE` | `/api/websites/{id}/` | Retrieve or delete owned website | `WebsiteDetailView` |
| `GET` | `/api/websites/{id}/pages/` | Filter (`all|with_archives|without_archives|monitored|recent`) & search `?q=` | `WebsitePagesView` |
| `POST` | `/api/websites/{id}/discover-pages/` | Multi-source inner-page discovery → `{created_count, source_summary, pages}` | `DiscoverPagesView` → `discover_inner_pages` |
| `GET` | `/api/websites/pages/{page_id}/history/` | Page-specific snapshots (`?refresh=true`, `?provider=`, `?date=`, `?sort=`) | `PageHistoryView` → `query_all_archive_providers` |
| `POST` | `/api/websites/pages/{page_id}/capture/` | `{snapshot_type}` → creates WebTrace `Snapshot` + optional `Notification` | `CapturePageNowView` → `capture_page_snapshot` |
| `GET` | `/api/websites/recent-searches/` | Recent searches for current user or anonymous session | `RecentSearchesView` |
| `POST` | `/api/websites/{id}/favorite/` | Toggle `FavoriteWebsite` | `ToggleFavoriteWebsiteView` |
| `GET/POST` | `/api/websites/competitors/` | List/create `CompetitorGroup` | `CompetitorGroupListCreateView` |
| `GET/PATCH/DELETE` | `/api/websites/competitors/{id}/` | Manage `CompetitorGroup` | `CompetitorGroupDetailView` |

### Archive Discovery (`/api/archives/`)
| Method | Route | Payload / Response Summary | Underlying View / Service |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/archives/search/` | `{url, date_from, date_to}` → unified snapshots + `provider_statuses` | `ArchiveSearchView` → `query_all_archive_providers` |
| `GET` | `/api/archives/providers/` | Supported provider metadata (`wayback`, `arquivo`, `commoncrawl`, `webtrace`) | `ArchiveProvidersView` |
| `GET` | `/api/archives/history/` | `?url=` direct multi-provider lookup | `ArchiveHistoryView` |
| `POST` | `/api/archives/commoncrawl-preview/` | `{snapshot_id}` → `{html_preview, filename}` | `CommonCrawlWarcPreviewView` → `fetch_warc_record_preview` |

### Snapshots (`/api/snapshots/`)
| Method | Route | Payload / Response Summary | Underlying View / Service |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/snapshots/{id}/` | Full `SnapshotDetailSerializer` payload | `SnapshotDetailView` |
| `GET` | `/api/snapshots/{id}/metadata/` | Lightweight status & `page_metadata` | `SnapshotMetadataView` |
| `GET` | `/api/snapshots/{id}/viewer/` | Snapshot details + `previous_snapshot_id` & `next_snapshot_id` | `SnapshotViewerView` |
| `GET` | `/api/snapshots/{id}/html/` | Serves stored HTML with strict sandbox CSP header | `SnapshotHtmlContentView` |
| `GET` | `/api/snapshots/{id}/replay/` | Same-origin sanitized archive replay proxy (strips scripts/redirects, lazy-loads images) | `SnapshotReplayView` |
| `GET` | `/api/snapshots/saved/` | Authenticated user's saved snapshots | `SavedSnapshotListView` |
| `POST` | `/api/snapshots/{id}/save/` | Toggle `SavedSnapshot` | `ToggleSaveSnapshotView` |

### Comparisons & ChangeLogs (`/api/comparisons/`)
| Method | Route | Payload / Response Summary | Underlying View / Service |
| :--- | :--- | :--- | :--- |
| `GET/POST` | `/api/comparisons/` | Create comparison `{snapshot_a, snapshot_b, comparison_type, is_saved}` | `ComparisonListCreateView` → `compute_snapshot_diff` |
| `GET/PATCH/DELETE` | `/api/comparisons/{id}/` | Retrieve, mark saved, or delete comparison | `ComparisonDetailView` |
| `POST` | `/api/comparisons/{id}/analyze/` | Runs Gemini AI analysis → updates `generated_report` | `ComparisonAnalyzeView` → `generate_gemini_change_report` |
| `GET` | `/api/comparisons/changelogs/` | List `ChangeLog` entries (`?website_id=`, `?page_id=`) | `ChangeLogListView` |

### Website Intelligence, Audits & Exports
- **Performance (`/api/performance/`)**: `POST /analyze/`, `GET /latest/`, `GET /{id}/` (`PerformanceReport`).
- **SEO & GEO (`/api/seo/`)**: `POST /analyze/`, `GET /latest/`, `GET /{id}/` (`SEOReport`).
- **Security (`/api/security/`)**: `POST /analyze/`, `GET /latest/` (`SecurityReport`).
- **Technology & DNS (`/api/technology/`)**: `POST /detect/`, `GET /latest/` (`TechnologyProfile`).
- **Accessibility (`/api/accessibility/`)**: `POST /analyze/`, `GET /latest/` (`AccessibilityReport`).
- **Crawler & Mobile (`/api/crawler/`)**: `POST /start/`, `GET /latest/`, `GET /{id}/`, `POST /mobile-analyze/`, `GET /mobile-latest/`.
- **AI & Reports (`/api/reports/`, `/api/ai/`)**: `GET /api/reports/`, `GET /api/reports/intelligence/`, `POST /api/reports/export/` (`pdf|json|csv`), `POST /api/ai/analyze/`.

### Monitoring, Notifications & Analytics
- **`/api/monitoring/`**: `GET/POST /`, `GET /summary/`, `GET/PATCH/DELETE /{id}/`, `POST /{id}/run-now/` (`run_monitoring_check`).
- **`/api/notifications/`**: `GET /`, `PATCH /{id}/read/`, `POST /read-all/`.
- **`/api/analytics/`**: `GET /website/{website_id}/` (`WebsiteAnalyticsView`), `GET /dashboard/` (`UserDashboardAnalyticsView`).

---

## 5. End-to-End Working Flows

### Flow A: URL Validation, SSRF Protection & Multi-Source Archive Query
1. Client sends `POST /api/websites/search/` with `{"url": "apple.com"}` or an inner-page URL.
2. `search_and_sync_website` calls `normalize_user_url(raw_url, resolve_dns=True)` in `security/url_security_service.py`:
   - Enforces `http`/`https`, rejects embedded credentials, blocks `BLOCKED_HOSTNAMES` and `BLOCKED_SUFFIXES`, resolves DNS via `socket.getaddrinfo`, and rejects any non-global/private/loopback/link-local IP.
3. Upserts `Website` (by `normalized_domain`), ensures homepage `TrackedPath(path='/')` and target `TrackedPath`, and logs `SearchHistory`.
4. Uses a `ThreadPoolExecutor(max_workers=2)` to concurrently execute:
   - `check_live_url_metadata` (via `safe_http_get`, extracting live HTTP status, `<title>`, favicon).
   - `query_all_archive_providers` (which fans out across Wayback CDX, Arquivo.pt, and Common Crawl in a 3-worker pool; failures in any one provider are isolated into `provider_statuses[name]`).
5. `persist_archive_snapshots` deduplicates against `(provider, timestamp)` on `tracked_path` and bulk-inserts new `Snapshot` rows inside `transaction.atomic()`.

### Flow B: Headless Capture, Diffing & AI Analysis
1. `POST /api/websites/pages/{page_id}/capture/` invokes `capture_page_snapshot`:
   - Re-validates URL safety with DNS resolution.
   - Launches headless Chromium (`sync_playwright`) with a `page.route('**/*', _route_guard)` interceptor that aborts any sub-request targeting private/local/blocked hosts.
   - Captures `full_page=True` PNG screenshot and DOM HTML; falls back to `safe_http_get` (`capture_status='partial'`) if headless browser fails.
   - Detects HTTP `401`/`403` walls and `CAPTCHA_MARKERS` without bypassing them.
   - Extracts normalized text and structured metadata (`extract_html_intelligence`), saves files to `MEDIA_ROOT`, links `previous_snapshot`, and persists `Snapshot`.
2. `POST /api/comparisons/` calls `compute_snapshot_diff(snap_a, snap_b)`:
   - Hydrates external Wayback/Arquivo snapshots if `extracted_text` is empty.
   - Computes `difflib.SequenceMatcher` similarity and unified diff lines, heading/nav/link/image/DOM deltas, and `ImageChops.difference` pixel variance when both screenshots exist.
3. `POST /api/comparisons/{id}/analyze/` calls `generate_gemini_change_report`:
   - Sends only actual extracted text excerpts, metadata, DOM summaries, and deterministic diffs to Gemini (`GEMINI_MODEL`) with `response_mime_type='application/json'` and strict anti-fabrication instructions. If `GEMINI_API_KEY` is unset, returns an explicit `status: 'unconfigured'` payload.

### Flow C: Background Scheduled Monitoring & Alerts
1. Creating/updating a `MonitoringConfiguration` computes `next_check_at` (`hourly`, `daily`, `weekly`, or `custom` minutes) and creates a `monitoring_started` `Notification`.
2. Celery Beat triggers `monitoring.tasks.dispatch_due_monitors` every minute, querying `MonitoringConfiguration.objects.filter(is_active=True, next_check_at__lte=now)` and enqueuing `execute_monitor_task.delay(cfg_id)`.
3. `run_monitoring_check(config_id)` captures a new snapshot, updates `last_checked_at` and `next_check_at`, handles failures (`consecutive_failures += 1` + `monitoring_failed` notification), or compares against `previous_snapshot`:
   - Meaningful changes (`change_percentage >= 1.5`, `visual_difference_percent >= 2.0`, or `title_changed`) create a `ChangeLog`, optionally generate a Gemini AI summary, and emit a `website_changed` `Notification` linking to `/compare?a={prev.id}&b={snap.id}`.

---

## 6. Security, Error Handling & Configuration

### Security Controls
- **SSRF Defense (`security/url_security_service.py`)**: Blocks `localhost`, `.local`/`.internal`/`.arpa` suffixes, `169.254.169.254` / `100.100.100.200`, non-standard ports (only `80`/`443`), private/loopback/link-local/multicast/reserved IPv4 & IPv6, and re-validates every HTTP redirect hop (`max_redirects=4`, `MAX_FETCH_SIZE_BYTES=5MB`).
- **Browser Sandboxing**: Playwright runs with `--no-sandbox` / `--disable-dev-shm-usage` and a `page.route` URL guard; `SnapshotHtmlContentView` serves stored HTML with `Content-Security-Policy: default-src 'none'; img-src * data:; style-src 'unsafe-inline' *;`.
- **Rate Limiting & Ownership**: DRF `AnonRateThrottle` (`120/minute`), `UserRateThrottle` (`300/minute`), `capture` (`20/minute`), and `IsAuthenticated` + `user=request.user` queryset scoping on monitoring, saved snapshots, notifications, favorites, and competitor groups.

### Error Handling
- `config.exceptions.custom_exception_handler` standardizes API errors.
- Archive provider failures never abort multi-source searches; per-provider error messages are returned in `provider_statuses`.
- Capture failures and Gemini unavailability persist partial/diagnostic states without losing saved snapshots.

### Required Environment Variables (`backend/.env`)
| Variable | Purpose |
| :--- | :--- |
| `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` | Core Django security and host settings |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | PostgreSQL connection credentials |
| `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | Redis and Celery broker/backend URLs |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Server-side Gemini API key and model (`gemini-2.5-flash`) |
| `PAGESPEED_API_KEY`, `CRUX_API_KEY` | Server-side Google PageSpeed Insights v5 and Chrome UX Report API keys |
| `STORAGE_BACKEND`, `MEDIA_ROOT`, `MEDIA_URL`, `AWS_*` | Local or S3-compatible media storage configuration |
| `CORS_ALLOWED_ORIGINS` | Allowed frontend origins (`http://localhost:5173`) |
| `PLAYWRIGHT_TIMEOUT_MS`, `MAX_FETCH_SIZE_BYTES` | Capture navigation timeout and HTTP fetch size cap |
