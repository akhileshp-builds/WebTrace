# WebTrace Frontend Architecture & Technical Reference

Comprehensive technical documentation for the **WebTrace** frontend (`frontend/`), grounded strictly in the React JSX components, hooks, contexts, services, utilities, and build configuration present in this repository.

---

## 1. Frontend Overview & Tech Stack

| Layer | Technology / Package | Exact Role in WebTrace |
| :--- | :--- | :--- |
| **UI Framework** | React `^18.3.1` (JavaScript + JSX only; zero TypeScript) | Functional components and hooks |
| **Build Tool & Dev Server** | Vite `7.3.x` (`@vitejs/plugin-react ^4.3.4`) | ESM bundling, HMR on port `5173`, `/api` & `/media` proxy to `127.0.0.1:8000` |
| **Styling** | Tailwind CSS `^3.4.17` + PostCSS + Autoprefixer | Utility-first styling in the **Orange (`#FF5500`), Black (`#09090B`), and White (`#FFFFFF`)** industrial design system |
| **Routing** | `react-router-dom ^7.1.1` | Client-side routing via `BrowserRouter`, `Routes`, `Route`, `useParams`, `useSearchParams`, `useNavigate`, `useLocation` |
| **HTTP Client** | `axios ^1.7.9` | Centralized API client (`src/services/api.js`) with JWT Bearer injection and automatic `401` token refresh |
| **State Management** | React Context (`AuthContext`, `ToastContext`) + Custom Hooks + Component State | Global auth/toast state and domain-specific data hooks (`useWebsiteHistory`, `useSnapshots`, `useMonitoring`) |
| **Data Visualization** | `recharts ^2.15.0` | Responsive `BarChart`, `PieChart`, and `AreaChart` evolution analytics |
| **Motion & Icons** | `framer-motion ^11.15.0` + `lucide-react ^0.468.0` | Hero entrance transitions and consistent iconography |
| **Interactive Background** | HTML5 `<canvas>` (`SpiderNetBackground.jsx`) | High-DPI node network with `window` cursor spotlight illumination |

---

## 2. Frontend Folder & File Structure

```text
frontend/
├── index.html
├── package.json
├── package-lock.json
├── postcss.config.js
├── tailwind.config.js
├── vite.config.js
└── src/
    ├── App.jsx
    ├── index.css
    ├── main.jsx
    ├── components/
    │   ├── calendar/
    │   │   └── InteractiveCalendar.jsx
    │   ├── common/
    │   │   ├── Badge.jsx
    │   │   ├── Button.jsx
    │   │   ├── Card.jsx
    │   │   ├── EmptyState.jsx
    │   │   ├── ErrorState.jsx
    │   │   ├── Modal.jsx
    │   │   ├── Skeleton.jsx
    │   │   ├── SpiderNetBackground.jsx
    │   │   └── Tabs.jsx
    │   ├── comparison/
    │   │   ├── AiReportPanel.jsx
    │   │   ├── DiffReportPanel.jsx
    │   │   └── DragCompareSlider.jsx
    │   ├── dashboard/
    │   │   └── EvolutionCharts.jsx
    │   ├── history/
    │   │   ├── InnerPageExplorer.jsx
    │   │   ├── ProviderStatusBar.jsx
    │   │   ├── SandboxedIframePreview.jsx
    │   │   ├── SnapshotList.jsx
    │   │   └── TimelineBar.jsx
    │   ├── intelligence/
    │   │   ├── AIIntelligencePanel.jsx
    │   │   ├── AccessibilityPanel.jsx
    │   │   ├── CrawlerMobilePanel.jsx
    │   │   ├── PerformancePanel.jsx
    │   │   ├── SEOPanel.jsx
    │   │   ├── ScoreCard.jsx
    │   │   ├── SecurityPanel.jsx
    │   │   └── TechnologyPanel.jsx
    │   ├── layout/
    │   │   ├── DashboardLayout.jsx
    │   │   ├── Footer.jsx
    │   │   └── Navbar.jsx
    │   ├── monitoring/
    │   │   └── MonitoringModal.jsx
    │   ├── notifications/
    │   │   └── NotificationBell.jsx
    │   └── search/
    │       └── HeroSearchBar.jsx
    ├── context/
    │   ├── AuthContext.jsx
    │   └── ToastContext.jsx
    ├── hooks/
    │   ├── useMonitoring.js
    │   ├── useSnapshots.js
    │   └── useWebsiteHistory.js
    ├── pages/
    │   ├── ComparePage.jsx
    │   ├── HomePage.jsx
    │   ├── LoginPage.jsx
    │   ├── MonitoringDashboard.jsx
    │   ├── NotFoundPage.jsx
    │   ├── RegisterPage.jsx
    │   ├── ReportsPage.jsx
    │   ├── SavedSnapshots.jsx
    │   ├── SettingsPage.jsx
    │   ├── SiteExplorer.jsx
    │   ├── SnapshotViewer.jsx
    │   └── UserDashboard.jsx
    ├── services/
    │   ├── analyticsService.js
    │   ├── api.js
    │   ├── archiveService.js
    │   ├── authService.js
    │   ├── comparisonService.js
    │   ├── intelligenceService.js
    │   ├── monitoringService.js
    │   ├── notificationService.js
    │   ├── snapshotService.js
    │   └── websiteService.js
    └── utils/
        ├── dateUtils.js
        ├── formatUtils.js
        └── urlUtils.js
```

### File & Module Definitions

#### Root & Entry Files
- **`index.html`**: Root HTML document loading `Inter` and `JetBrains Mono` fonts and setting `#09090B` dark canvas body styling.
- **`vite.config.js`**: Vite configuration with `@vitejs/plugin-react` and dev server proxy (`/api` and `/media` → `http://127.0.0.1:8000`).
- **`tailwind.config.js`**: Theme extensions defining `obsidian` surfaces (`950: #09090B`, `900: #121215`, `850: #0E0E11`, `800: #1A1A1E`, `700: #242429`), `signal` (`#FF5500`, `#FF6A1A`, `#E04800`), and `slate` mapped to `colors.zinc`.
- **`src/index.css`**: CSS variables (`--wt-*`), scrollbar styling, and `.wt-grid-bg` (`#1F1F24` 24px dot-grid pattern).
- **`src/main.jsx`**: React 18 `createRoot` mount.
- **`src/App.jsx`**: Wraps `BrowserRouter`, `AuthProvider`, `ToastProvider`, mounts `SpiderNetBackground` (`z-0`), and renders `Navbar`, `Routes`, and `Footer` inside `relative z-10`.

#### Pages (`src/pages/`)
- **`HomePage.jsx`**: Landing page with hero heading (`"Every Website Has a Story."`), `HeroSearchBar`, 3-step *How WebTrace Works* cards, and 6-card *Feature Overview* grid.
- **`SiteExplorer.jsx`**: Website dashboard (`/explore/:websiteId`) hydrating immediately from router state (`hydrateFromSearchResult`) and organizing `Overview` (category `ScoreCard`s + `EvolutionCharts`), `History`, `Inner Pages`, `Performance`, `SEO & GEO`, `Security`, `Tech Stack`, `Accessibility`, `Crawler & Mobile`, `AI Insights`, `Compare`, `Monitoring`, and `ChangeLogs`.
- **`SnapshotViewer.jsx`**: Dedicated viewer (`/snapshots/:id`) with `Desktop`/`Tablet`/`Mobile` viewport switcher, **Visual Replay / Fast Text & Metadata** toggle, prev/next snapshot navigation, Common Crawl WARC preview trigger, full-page screenshot display, and `SandboxedIframePreview` backed by `/api/snapshots/<id>/replay/`.
- **`ComparePage.jsx`**: Comparison studio (`/compare`) supporting URL query params (`?a=&b=`) or website/snapshot pickers, three modes (`side_by_side`, `slider`, `diff`), Gemini AI report generation, and saving comparisons.
- **`MonitoringDashboard.jsx`**: Continuous tracking dashboard (`/monitoring`) with summary cards, active monitor controls (frequency selector, `Check Now`, `Pause`/`Resume`, `Delete`), recent `ChangeLog` feed, and `CompetitorGroup` creation.
- **`UserDashboard.jsx`**: Authenticated overview (`/dashboard`) with Recharts `AreaChart` capture activity, tracked/favorite websites, and recent searches inside `DashboardLayout`.
- **`SavedSnapshots.jsx`**: Bookmarked snapshots list (`/dashboard/saved`) with view and unsave actions.
- **`ReportsPage.jsx`**: Saved comparisons, Gemini executive summaries, and `ChangeLog` history (`/dashboard/reports`).
- **`SettingsPage.jsx`**: Account preferences (`/dashboard/settings`) for email, organization, default monitoring frequency, and in-app notifications.
- **`LoginPage.jsx` & `RegisterPage.jsx`**: Authentication forms connected to `AuthContext`.
- **`NotFoundPage.jsx`**: 404 fallback route.

#### Layout & Feature Components (`src/components/`)
- **`layout/Navbar.jsx`**: Sticky `#09090B` header with `backdrop-blur-md`, `#1E1E22` hairline border, navigation links, `NotificationBell`, and auth controls.
- **`layout/Footer.jsx`**: Minimal footer with external archive references (`web.archive.org`, `arquivo.pt`, `commoncrawl.org`).
- **`layout/DashboardLayout.jsx`**: Two-column sidebar + main content shell for authenticated dashboard pages.
- **`common/`**: Reusable primitives (`Button.jsx`, `Badge.jsx`, `Card.jsx`, `Modal.jsx`, `Tabs.jsx`, `Skeleton.jsx`, `EmptyState.jsx`, `ErrorState.jsx`, `SpiderNetBackground.jsx`).
- **`search/HeroSearchBar.jsx`**: URL validation, duplicate-submit guard, loading state, example sites, and recent searches.
- **`history/ProviderStatusBar.jsx`**: Per-provider status pills (`ok`/`Unavailable`, record counts) and `archive.today` / `archive.ph` external links.
- **`history/SandboxedIframePreview.jsx`**: Wraps `<iframe sandbox="" />` with a `#0B0D10` / `#13161C` + `#FF5500` animated radar/shimmer preloader, cycling status messages, `20000ms` timeout detection, and fallback card with **Retry Preview** / **Open Original Snapshot**.
- **`intelligence/*` (`ScoreCard.jsx`, `PerformancePanel.jsx`, `SEOPanel.jsx`, `SecurityPanel.jsx`, `TechnologyPanel.jsx`, `AccessibilityPanel.jsx`, `CrawlerMobilePanel.jsx`, `AIIntelligencePanel.jsx`)**: Modular panels for PageSpeed/CrUX/Waterfall, SEO/GEO, Security headers/TLS/DNS, Tech stack/RDAP, WCAG DOM checks, site crawler/mobile responsiveness, and Gemini AI + PDF/JSON/CSV exports.
- **`history/InnerPageExplorer.jsx`**: Hierarchical path-segment tree with route search, filter chips (`All Pages`, `With Archives`, `No Archives Yet`, `Monitored`), discovery source labels, and `Discover Inner Pages` button.
- **`history/TimelineBar.jsx`**: Chronological year selector with capture counts and prev/next year buttons.
- **`calendar/InteractiveCalendar.jsx`**: Month/year dropdowns, 7-column date grid, provider-colored dot indicators, capture counts per day, and date selection.
- **`history/SnapshotList.jsx`**: Source filter pills, sorting (`newest`, `oldest`, `provider`, `type`), snapshot cards, compare selection toggle, and bookmark toggle.
- **`comparison/DragCompareSlider.jsx`**: Interactive before/after screenshot reveal with mouse/touch drag, range slider, and `Reset (50%)`.
- **`comparison/DiffReportPanel.jsx`**: Displays `summary_metrics`, `verification_notes`, `confirmed_textual_changes`, `confirmed_structural_changes`, and `visual_differences`.
- **`comparison/AiReportPanel.jsx`**: Renders structured Gemini AI report sections (`executive_summary`, `design_changes`, `content_changes`, `navigation_changes`, `added_sections`, `removed_sections`, `pricing_changes`, `seo_metadata_changes`, `important_observations`).
- **`monitoring/MonitoringModal.jsx`**: Modal form to schedule `hourly`, `daily`, `weekly`, or `custom` monitoring with AI summary toggle.
- **`dashboard/EvolutionCharts.jsx`**: Recharts visualizations (`Snapshots by Year`, `Archive Source Distribution`, `Recent Monthly Snapshot Volume`, `Detected Changes Over Time`) and `WebTrace Visual Capture Gallery`.
- **`notifications/NotificationBell.jsx`**: Polls `/api/notifications/` every 45 seconds, tracks unread dot, marks single/all notifications read.

#### Hooks, Contexts, Services & Utils
- **`context/AuthContext.jsx` & `ToastContext.jsx`**: Global JWT session lifecycle and toast notification queue.
- **`hooks/useWebsiteHistory.js`, `useSnapshots.js`, `useMonitoring.js`**: Encapsulated async data fetching and loading/error state.
- **`services/*.js`**: Modular Axios wrappers for every backend domain.
- **`utils/urlUtils.js`, `dateUtils.js`, `formatUtils.js`**: Client-side URL validation/SSRF pre-check, date formatting, and provider metadata mapping.

---

## 3. Component Architecture & Hierarchy

### Page-to-Component Composition
```text
App.jsx (AuthProvider + ToastProvider + SpiderNetBackground + Navbar + Footer)
├── HomePage
│   └── HeroSearchBar
├── SiteExplorer (/explore/:websiteId)
│   ├── ProviderStatusBar
│   ├── Tabs
│   ├── [History Tab] TimelineBar + InteractiveCalendar + SnapshotList
│   ├── [Pages Tab] InnerPageExplorer
│   ├── [Overview Tab] EvolutionCharts (Recharts)
│   ├── [Reports Tab] ChangeLog Cards
│   └── MonitoringModal
├── SnapshotViewer (/snapshots/:id)
│   └── Viewport Switcher + Sandboxed <iframe> / Screenshot / WARC Preview
├── ComparePage (/compare)
│   ├── [side_by_side] Dual Snapshot Cards (Screenshot or Sandboxed <iframe>)
│   ├── [slider] DragCompareSlider
│   ├── [diff] DiffReportPanel
│   └── AiReportPanel
├── MonitoringDashboard (/monitoring)
│   └── Summary Cards + Monitor Controls + Change Feed + Competitor Group Form
└── DashboardLayout (UserDashboard, SavedSnapshots, ReportsPage, SettingsPage)
```

### Shared UI Primitives & Key Props
- **`Button`** (`Button.jsx`): `variant` (`primary | secondary | ghost | danger | outline`), `size` (`sm | md | lg`), `loading`, `disabled`.
- **`Badge`** (`Badge.jsx`): `tone` (`neutral | blue | purple | emerald | amber | rose | signal`).
- **`Card`** (`Card.jsx`): `hover` boolean, `#121215` fill with `1px solid #242429`.
- **`Tabs`** (`Tabs.jsx`): `tabs` (`[{ id, label, icon, count }]`), `activeTab`, `onChange`.
- **`Modal`** (`Modal.jsx`): `open`, `onClose`, `title`, `subtitle`, `maxWidth`; closes on `Escape`.
- **`EmptyState`** (`EmptyState.jsx`): `icon`, `title`, `description`, `actions`.
- **`ErrorState`** (`ErrorState.jsx`): `title`, `message`, `onRetry`.

### Design System Tokens
- **Canvas & Surfaces**: `#09090B` (canvas), `#121215` (cards), `#1A1A1E` (hover/elevated), `#0E0E11` (inputs).
- **Borders**: `#242429` (cards/buttons), `#1E1E22` (nav/footer hairlines), `#27272A` (inputs).
- **Foreground**: `#FFFFFF` (primary), `#A1A1AA` (secondary), `#63636E` (muted).
- **Accent**: `#FF5500` (Signal Orange), `#FF6A1A` (hover), `#E04800` (active), `rgba(255, 85, 0, 0.12)` tint.

---

## 4. Key Working Functions, Hooks & State Management

### Global Contexts
- **`AuthContext.jsx`**:
  - On mount, checks `localStorage.getItem('webtrace_access_token')` and hydrates `user` via `authService.getProfile()`.
  - Exposes `{ user, loading, login, register, logout, refreshProfile }`, persisting `webtrace_access_token` and `webtrace_refresh_token` in `localStorage`.
- **`ToastContext.jsx`**:
  - Exposes `addToast(message, type, duration)` with auto-dismissal (`4200ms` default).

### Custom Hooks
- **`useWebsiteHistory.js`**: Manages `website`, `pages`, `selectedPage`, `snapshots`, `providerStatuses`, `externalLinks`, `liveInfo`, `loading`, `discovering`, and `error`. Exposes `loadWebsite(websiteId, initialPageId)`, `selectPage(page, params)`, and `runDiscovery()`.
- **`useSnapshots.js`**: Manages `capturing` and `captureError`; exposes `captureNow(pageId, snapshotType)` and `toggleSave(snapshotId)`.
- **`useMonitoring.js`**: Manages `monitors`, `summary`, `loading`, and `error`; exposes `fetchMonitoring()`.

### API Client & Token Refresh (`src/services/api.js`)
- Axios instance configured with `baseURL: '/api'` and `timeout: 45000`.
- Request interceptor attaches `Authorization: Bearer <token>` from `localStorage`.
- Response interceptor catches `401`, attempts `POST /api/auth/token/refresh/` once (`_retry` flag), updates stored tokens, and retries the original request.

### Utilities
- **`urlUtils.js` (`validateAndNormalizeInput`)**: Prepends `https://` if missing, rejects non-HTTP(S) schemes, blocks `localhost`, `127.0.0.1`, `0.0.0.0`, `::1`, `169.254.169.254`, private RFC1918 ranges (`10.*`, `192.168.*`, `172.16-31.*`), `.local`/`.internal`, and returns `{ valid, normalizedUrl, domain, path, isHomepage }`.
- **`dateUtils.js`**: `formatDateTime`, `formatShortDate`, `formatRelativeTime`.
- **`formatUtils.js`**: `PROVIDER_META`, `getProviderMeta`, `formatNumber`.

---

## 5. User Journeys & Frontend Working Flows

### Journey 1: Searching a Domain/Inner URL & Navigating Timeline/Calendar
1. User enters a URL (e.g., `apple.com` or `apple.com/pricing`) in `HeroSearchBar.jsx` and submits.
2. `validateAndNormalizeInput` validates and normalizes the URL client-side; `submittingRef` prevents duplicate submissions.
3. `websiteService.searchWebsite(normalizedUrl)` posts to `/api/websites/search/`, then navigates to `/explore/${websiteId}?page=${pageId}` passing `initialSearchResult` in router `state`.
4. `SiteExplorer.jsx` calls `loadWebsite` (`useWebsiteHistory`), populating website metrics, `ProviderStatusBar`, `TimelineBar`, `InteractiveCalendar`, and `SnapshotList`.
5. Clicking a year in `TimelineBar` updates `selectedYear` and syncs `InteractiveCalendar`; clicking a highlighted date sets `selectedDate` and filters `SnapshotList` via `useMemo`.
6. Switching to `Inner Pages` renders `InnerPageExplorer`, where `Discover Inner Pages` calls `runDiscovery()` (`POST /api/websites/${id}/discover-pages/`) and selecting any route triggers `selectPage(page)` to load its independent history.

### Journey 2: Capturing, Selecting Two Snapshots & Visual/DOM Comparison
1. In `SiteExplorer.jsx`, clicking **Capture Now** invokes `captureNow(selectedPage.id)` (`POST /api/websites/pages/${id}/capture/`) and prepends the new WebTrace `Snapshot` to state.
2. Selecting two snapshots via **Compare** in `SnapshotList` populates `compareSelection` (max 2 items) and activates the sticky compare bar, navigating to `/compare?a=${idA}&b=${idB}`.
3. `ComparePage.jsx` calls `comparisonService.createComparison(idA, idB, mode)` (`POST /api/comparisons/`), receiving `snapshot_a_detail`, `snapshot_b_detail`, and `diff_result`.
4. User switches between:
   - **Side-by-Side**: Screenshots or sandboxed `<iframe>` previews.
   - **Drag Slider**: `DragCompareSlider` updates `clipPath: inset(0 ${100 - position}% 0 0)` via pointer/touch/range events.
   - **Difference Report**: `DiffReportPanel` renders textual, structural/DOM, and pixel variance sections.
5. Clicking **Generate Gemini AI Report** calls `comparisonService.analyzeComparison(comparison.id)` and renders `AiReportPanel`.

### Journey 3: Scheduling Monitoring & Viewing Change Reports
1. Clicking **Start Monitoring** opens `MonitoringModal.jsx`, which submits `monitoringService.createMonitor` (`POST /api/monitoring/`) with `tracked_path`, `frequency`, `custom_interval`, and `ai_analysis_enabled`.
2. On `/monitoring` (`MonitoringDashboard.jsx`), `useMonitoring` loads `/api/monitoring/` and `/api/monitoring/summary/`. Users can change frequency, trigger `Check Now` (`POST /api/monitoring/${id}/run-now/`), `Pause`/`Resume`, delete monitors, or create `CompetitorGroup`s.
3. `NotificationBell.jsx` polls `/api/notifications/` and links directly to `/compare?a=...&b=...` or `/snapshots/${id}` when changes or captures occur.

---

## 6. Routing, Sandboxing & Environment Setup

### Application Routes (`src/App.jsx`)
| Path | Component | Access |
| :--- | :--- | :--- |
| `/` | `HomePage` | Public |
| `/login` | `LoginPage` | Public |
| `/register` | `RegisterPage` | Public |
| `/explore/:websiteId` | `SiteExplorer` | Public (auth enables favorites & monitoring creation) |
| `/snapshots/:id` | `SnapshotViewer` | Public |
| `/compare` | `ComparePage` | Public (auth enables saving comparisons) |
| `/monitoring` | `MonitoringDashboard` | Requires sign-in (shows sign-in `EmptyState` if unauthenticated) |
| `/dashboard` | `UserDashboard` | Requires sign-in |
| `/dashboard/saved` | `SavedSnapshots` | Authenticated |
| `/dashboard/reports` | `ReportsPage` | Authenticated |
| `/dashboard/settings` | `SettingsPage` | Authenticated |
| `*` | `NotFoundPage` | Public |

### Snapshot & Iframe Sandboxing Rules
- In `SnapshotViewer.jsx` and `ComparePage.jsx`, all external archive replays, WebTrace HTML snapshots (`/api/snapshots/${id}/html/`), and Common Crawl WARC `srcDoc` previews render inside `<iframe sandbox="" ... />`.
- Empty `sandbox=""` disables scripts, forms, popups, and same-origin access so archived third-party content can never read `localStorage` JWT tokens or WebTrace application state.
- Responsive preview switching (`Desktop: 100%`, `Tablet: 768px`, `Mobile: 390px`) constrains container width safely without executing archived JS.

### Frontend Environment & Proxy Setup
- No secret keys or `VITE_*` API keys are used or exposed in the frontend; Gemini AI and archive credentials stay strictly on the Django backend.
- Local development uses `vite.config.js` to proxy `/api` and `/media` requests to `http://127.0.0.1:8000`.
- Start locally with:
  ```bash
  cd frontend
  npm install
  npm run dev
  ```
