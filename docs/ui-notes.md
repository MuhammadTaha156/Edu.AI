# UI notes (Phase 2)

How the Stitch export in `design-preference/` was turned into the frontend foundation, and where the
implementation differs on purpose. Read with `implementation_plan.md` Phase 2 and `design-preference/precision_academic/DESIGN.md`.

## What the Stitch export contains

12 screens as `code.html` + `screen.png`, and `DESIGN.md`. Each HTML file is self-contained: Tailwind from a CDN,
Inter and Material Symbols from Google Fonts, hand-drawn CSS/SVG charts, `href="#"` links (no routing).
Nothing in it is reusable as code. The implementation re-creates the markup as React components and takes
only the tokens, spacing, type scale and layout rules.

## Design tokens (`frontend/src/index.css`)

Source: the `tailwind.config` block repeated in every Stitch HTML file (the values the screens render with, decision D-12),
checked against `DESIGN.md`.

| Token group | Notes |
|---|---|
| Colours | The full Material-style set (`surface`, `surface-container-*`, `on-surface-variant`, `outline-variant`, `primary`, `primary-container`, ...). Class names match the Stitch markup. |
| Semantic | `success`, `warning`, `danger` (+ `-container`) from the DESIGN.md prose, used for chips and charts. |
| Radius | `lg` 8 px (controls), `xl` 12 px (cards), `full` (pills). |
| Spacing | `space-xs/sm/md/lg/xl`, `gutter`, `margin`, so `p-space-md` etc. match the Stitch classes. |
| Type | `headline-*`, `title-*`, `body-*`, `label-*` with size, line height, tracking and weight. Inter, self-hosted. |
| Elevation | `shadow-card` (soft ambient) and `shadow-overlay`. |

## Component library

| Folder | Contents |
|---|---|
| `components/ui` | Button, IconButton, Input, PasswordInput, Select, Textarea, Checkbox, Radio, Slider, Toggle, Badge, Card, KpiCard, Tabs, Modal, Toast, DataTable, Pagination, EmptyState, Skeleton, ProgressBar, Tooltip, Avatar, Notice, Icon |
| `components/charts` | BarChartCard (single, grouped, horizontal, per-bar colours), LineChartCard (line or flat-area), ScatterChartCard, ScoreRing, ChartCard, ChartTooltip |
| `components/layout` | AppShell, Sidebar, Topbar, Breadcrumbs, PageHeader, UserMenu, DevPreviewPanel |

Each follows the DESIGN.md rules: 1 px `outline-variant` borders, 40 px controls, indigo focus ring, uppercase 11 px table headers,
`tabular-nums` on numbers, flat charts with dashed light gridlines and white bordered tooltips.

## Icons

Material Symbols (export) are replaced by Lucide (approved set, 1.5 px outline). `lib/icons.js` maps each Material name to a
Lucide icon, so a design name can be looked up directly.

## Screens built in Phase 2

| Screen | Source | Notes |
|---|---|---|
| Sign in / Register | `edu.ai_login_registration` | Faithful layout. Register changed per D-01 (see deviations). |
| Forgot password, Reset password | not in the export | Composed from the sign-in components (audit rows A-03). |
| App shell (sidebar, top bar, breadcrumbs, user menu) | all staff screens + `edu.ai_student_dashboard` | One shell, items filtered by role (D-10). |
| 403, 404, route error | not in the export | PRD section 12.2 "Not Found Page". |
| Placeholder pages for every nav item | n/a | Each states its phase, Stitch reference and planned endpoints. No data, no API calls. |

Dashboards, directory, attendance, assignments, analytics, prediction, at-risk and import screens are built in their own phases.

## Deviations from the Stitch export, and why

| # | Deviation | Reason |
|---|---|---|
| 1 | Register form asks for Student ID + registered email; Full Name and the Student/Teacher selector are removed. | Approved D-01: students register against an existing record; teacher accounts are created by an administrator. |
| 2 | "SOC2 Type II & FERPA Compliant" footer claim removed. | No such certification is documented (audit row K-05). |
| 3 | Sidebar footer "Fall Semester 2026 / Model v4.2 Active" removed. | Fabricated demo values. Real term and model version will come from the API. |
| 4 | Feature copy "validated institutional machine learning models" reworded to "decision support, not final grades". | No model exists or is validated; PRD section 11.5 requires this wording. |
| 5 | Chip text uses darker tones (`on-success-container` #166534, `on-warning-container` #92400e, `on-danger-container` #991b1b). Backgrounds and chart colours are unchanged. | The DESIGN.md pairs (e.g. #D97706 on #FEF3C7) are about 3:1, below the 4.5:1 required for small text (PRD NFR-04). |
| 6 | Icons are Lucide, not Material Symbols. | Approved stack. |
| 7 | Charts are Recharts, not CSS/SVG. Entry animation is skipped for `prefers-reduced-motion`. | PRD FR-12; accessibility. |
| 8 | Top-bar search is shown but disabled; help icon and notification dot omitted. | Search is a later P2 feature; no help content or notifications exist yet. |
| 9 | Student sidebar also lists ML Predictions and Interventions. | Navigation matrix (D-10) and PRD section 12.2 (My Performance Predictions, recommendations); the export's student sidebar has six items. |
| 10 | Performance category and risk level use separate colour mappings. | Approved D-04: they are different fields. |
| 11 | Sign-in "Remember me" kept; it will choose `localStorage` vs `sessionStorage` in Phase 3. | Approved JWT storage rules. |

## Design additions in Phase 4 (no Stitch screen)

These screens are composed from the existing component library and tokens, following the Student Directory table layout and the
Settings tab card style in the export.

| Screen | Route | Notes |
|---|---|---|
| Academic structure | `/classes` | Administrators get underline tabs (Classes, Subjects, Departments, Academic terms), with the tab kept in `?tab=`. Each tab has a toolbar (search and filters on the left, primary action on the right), a DataTable, pagination and modal forms. Teachers see a read-only "My Classes" list with a detail dialog. |
| Users & Teachers | `/users` | Same table pattern. Status chips: Active (success), Pending verification (warning), Inactive (neutral), plus a "Must change password" warning chip. The temporary password appears once, in its own dialog with a copy button. |
| Settings | `/settings` | One card per settings group, each with its own Save and Discard. A live points total for the risk weights, the policy version as a chip, and an info notice for the prediction model. Teachers and students see a read-only summary. |
| Multi-select | `CheckboxList` | Searchable checkbox list, used to assign teachers and subjects. An assigned item that is no longer active stays listed with a warning hint until it is removed. |

## Phase 5 screens

| Screen | Source | Differences from the export, and why |
|---|---|---|
| Student Directory | `edu.ai_student_directory` | Status and performance filters, Status column and Deactivate added (C-01). Add/Edit Student modal designed from existing form components (C-02). Avatars are initials; the export's photos are stock images. |
| Student Profile | `edu.ai_student_profile` | CGPA and rank removed (D-06). The fourth KPI card shows the average assignment score. LMS indicator removed (K-02). Export Report and Log Intervention left out until Phases 13 and 12. ML Prediction Summary shows "pending" with no numbers; the export's "Demo Data" values are not reproduced. "Academic Risk Indicators" is renamed "Academic Indicators" because they are observed facts, not a risk level. An Academic History tab is added (FR-03). |
| Attendance Management | `edu.ai_attendance_management` | Matches the layout. The KPI card says "Selected day" because any past date can be opened. Save stays disabled until every student is marked. Administrators see the same screen read-only. |
| Assignments & Examinations | `edu.ai_assignments_examinations` | The pill tabs are the sidebar's Assignments and Examinations pages. "Upcoming" and "Scheduled" are not built (no exam scheduling in v1). Letter grades are replaced by the D-04 category badge. The grade-tier tiles are omitted, because no grade scale exists. Marks entry opens per assignment in a dialog instead of a fixed side panel. |
| Log study hours card, Class Participation grid | design additions (D-03) | Built from Card, Select, Input, Badge and the table pattern. The participation rubric is shown as chips beside the grid. |

## Phase 6 dashboards

All three follow their Stitch layouts: KPI row, two chart rows, then the activity and attention panels. The differences are
listed in `docs/testing/phase6_report.md` section 6. In short:
- No risk levels or predicted scores are shown while ML is pending, and the attention list is labelled "Needing Attention".
- Attendance uses Present/Absent/Leave.
- A comparison appears only when both values exist.
- Every chart has a screen-reader table with the same values.
- The student dashboard adds the subject-wise chart (B-03) and keeps the Log study hours card.
- Settings gains an "Institution" card for the time zone.

## Decisions applied that are still "Proposed default"

D-10 (navigation matrix), D-12 (token source), D-13 (single name "Performance Analytics"), D-09 (Student ID shown as `STU-YYYY-NNNN` example only; the form
does not enforce that format). Confirm or change them before Phase 3.

## Stub authentication

`features/auth/AuthProvider.jsx` is **not authentication**. It lets a development build preview the three roles and exercises the route
guards. Production builds can never be signed in. Phase 3 replaces it. See `frontend/README.md`.

## Verification

Lint, unit/integration tests (Vitest + Testing Library) and a production build pass. Screenshots of the implemented screens are in
`docs/testing/phase2-screenshots/`. They were taken with headless Edge. Mobile views were captured in a true 390 px iframe because
headless Edge enforces a minimum window width.
