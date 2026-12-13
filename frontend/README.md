# Edu.AI frontend

React 19 + Vite 8 + Tailwind CSS 4 + React Router 7 + Axios + Recharts + Lucide React.

```powershell
npm install
npm run dev        # http://localhost:5173 (backend expected at VITE_API_BASE_URL, default http://localhost:8000)
npm run lint
npm run test       # Vitest + Testing Library
npm run build
```

Copy `.env.example` to `.env.local` to change `VITE_API_BASE_URL`. Only `VITE_*` variables reach the browser. Never put secrets in them.

## Structure (`src/`)

| Path | Purpose |
|---|---|
| `app/` | Router, route guards, navigation table (`navigation.js` is the single source for sidebar and routes) |
| `api/` | Axios client (base URL, auth hook, error envelope mapping) and one module per backend area |
| `components/ui/` | Design-system primitives: Button, Input, Badge, Card, KpiCard, Tabs, Modal, Toast, DataTable, ... |
| `components/charts/` | Recharts wrappers styled to the design: bar, line/area, scatter, score ring |
| `components/layout/` | AppShell, Sidebar, Topbar, Breadcrumbs, PageHeader, UserMenu |
| `features/` | One folder per module (auth, shared, dev ...) |
| `hooks/`, `lib/` | Shared hooks; constants, icon map, helpers |
| `index.css` | Tailwind import and the design tokens from `design-preference/precision_academic/DESIGN.md` |

## Phase 2 status

Layout, navigation, component library, charts and the public auth screens (static) are in place. Pages for later
phases are documented placeholders that list their planned endpoints; nothing calls an endpoint except `GET /health`.

`features/auth/AuthProvider.jsx` is a **stub**, not authentication. In `npm run dev` it lets you preview each role
(sign-in page buttons, sidebar panel, or `?as=admin|teacher|student`). Production builds can never sign in.
Real sign-in arrives in Phase 3.

Dev-only gallery of every component: `/dev/components` (after choosing a preview role).

Design notes and deviations from the Stitch export: `docs/ui-notes.md`.
