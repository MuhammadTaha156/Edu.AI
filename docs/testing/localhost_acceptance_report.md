# Localhost acceptance report (Phases 1–6)

Date: 14 December 2026. Tested code: commit `7f31424` (Phase 6 docs, HEAD of `main`, 17 commits ahead of `origin/main`, not pushed).
Scope: testing only. No features were added and nothing in the product was fixed.

> **Later change (same day):** student registration was changed afterwards to activate the account at once, with no email
> verification (see the root `README.md`, sections 6 and 16). Where this report mentions verifying a student account through a
> logged link, that describes the flow as tested here, before the change. The open UI issues B-01 to B-07 are unchanged.

## 1. Summary

| Area | Result |
|---|---|
| Backend unit and integration tests | 453 passed, 37 skipped (real-MongoDB contract tests, opt-in) |
| Frontend lint, build, bundle check | Pass (oxlint 0 warnings; build OK; no dev-only code in the bundle) |
| Frontend unit tests (Vitest) | 206 tests; 1 different test failed in 2 of 3 full runs, all pass alone: **flaky under load** (see B-05) |
| API end-to-end on Atlas (Phases 3–6) | **192 / 192** checks pass (47 + 49 + 65 + 31) |
| Browser end-to-end (Phases 5–6 regression) | **63 / 63** pass (35 + 28) |
| Browser acceptance run (this report: roles, guards, states, 4 widths) | 57 / 61 pass. The 4 failures are real findings: 3 responsive overflow, 1 console 403 (B-01, B-02, B-03) |
| Real database `edu_ai` | Not reset, not modified by tests (see section 7) |

Overall: functionality, authentication and role isolation pass. Responsive layout has a real defect on the dashboards at tablet and phone widths (B-01). This was not caught before because the earlier overflow check was too lenient (see B-01).

## 2. Pre-flight

- Read: `implementation_plan.md`, `PRD.MD`, `docs/testing/phase3_auth_report.md`, `phase4_report.md`, `phase5_report.md`, `phase6_report.md`. None of `PRD.MD`, `implementation_plan.md` or `design-preference/` was modified (git reports 0 changes).
- **Uncommitted Phase 7 work set aside.** Before this request the working tree held uncommitted Phase 7 backend work (new analytics service, routes and tests). So that this test covers exactly the approved Phase 1–6 code, it was set aside without deleting anything:
  - `git stash` entry: `stash@{0}: phase7-wip-backend (set aside for localhost acceptance testing)`
  - a copy of every file and a diff in `%TEMP%\eduai_edit\phase7_wip_backup\`
  - restore later with `git stash pop` (only if you want to continue Phase 7).
- **Index note (already applied before this request):** during that Phase 7 work, three additive indexes were created on the real `edu_ai` (`ix_attendance_term_class`, `ix_assignments_term_class`, `ix_records_term_class`). They are empty-collection indexes, change no data, and the Phase 6 code ignores them. They can stay, or be dropped on request.
- Environment: Python 3.14.10 (`backend/venv`), Node 26.13.1, npm 11.20.0. `backend/.env` defines `MONGODB_URL`, `DATABASE_NAME`, `SECRET_KEY` (values not read or printed). `backend/.env` is git-ignored and not tracked.
- Real database before testing: `users` 2 (both active administrators), `audit_logs` 2, every other collection 0. No leftover test databases.

## 3. Servers (left running)

| | URL | Result |
|---|---|---|
| Frontend (Vite dev) | **http://localhost:5173/** | 200, title "Edu.AI" |
| Backend (FastAPI/Uvicorn) | **http://127.0.0.1:8000** | started; API docs at http://127.0.0.1:8000/docs |
| Health | http://127.0.0.1:8000/health | 200: `status ok`, `database ok` (Atlas reachable), `model pending` |
| CORS | preflight from `http://localhost:5173` | 200, `Access-Control-Allow-Origin: http://localhost:5173`; foreign origin rejected (400) |

Startup log: database `edu_ai`, scheme `mongodb+srv`, JWT secret configured and long enough, `email_backend: log` with the warning that links are written to the backend log, not sent. **No email is delivered**; verification and reset links appear only in the backend terminal.

Only `/health` exists; `/health/ready` and `/api/v1/health` return 404 (by design, not a defect).

## 4. How the roles were tested, and why

The real `edu_ai` has two administrators and **no** departments, classes, teachers, students or records. Teacher and student flows cannot be exercised there without creating academic data, which needs your approval. They were therefore run against **throwaway databases** (`eduai_test_e2e_*` on the same Atlas cluster, created per run and dropped afterwards; none left over). All names in screenshots (Aarav Sharma, Meera Nair, …) are synthetic test fixtures, not real people.

What you can do on the running servers right now: sign in with your existing administrator account. Everything else is empty until real data is entered (see section 9).

## 5. Results by role

All items below ran against the real backend, real frontend and Atlas (throwaway DB). "API" = API e2e suite, "UI" = browser run.

### Administrator — pass
| Check | Result |
|---|---|
| Sign in; dashboard with real counts, charts, attendance, departments, activity feed, attention list (UI) | Pass |
| Empty institution shows empty states and no invented numbers (API + UI) | Pass |
| Users & teachers: create teacher (temporary password, forced change), deactivate/reactivate (API, UI modal) | Pass |
| Students: create (ID `STU-YYYY-NNNN`), search, duplicate email 409, deactivate with linked account (API, UI modal and validation) | Pass |
| Departments, subjects, classes, terms: create, duplicates 409, single current term, inactive rules (API, UI) | Pass |
| View attendance, assignments, examinations; admin may not record attendance (403) but corrects marks (API, UI) | Pass |
| Institution settings, thresholds, risk policy versioning, time zone (API, UI) | Pass |
| Audit log lists real changes; teachers cannot read it (403) (API, UI) | Pass |

### Teacher — pass
| Check | Result |
|---|---|
| Sign in; dashboard limited to assigned classes (API, UI) | Pass |
| My Classes, roster, student profiles of own classes (API, UI) | Pass |
| Record attendance; re-saving updates, future dates refused (API) | Pass |
| Create assignments and enter marks; marks above maximum refused (API) | Pass |
| Enter, add to and correct examination results (API) | Pass |
| Record monthly participation (API, UI page loads at all widths) | Pass |
| Another teacher's class or student: 404 via API, "not found" in the UI, no data shown | Pass |
| `/users` shows the access-denied page; cannot create classes/departments or change settings (403) | Pass |

### Student — pass
| Check | Result |
|---|---|
| Register with Student ID + email, verify (link from the log-only email), sign in (API, UI) | Pass |
| Dashboard and My Academic Record show own data only (API, UI) | Pass |
| Own attendance, assignments, examination results, academic history (API, UI) | Pass |
| Submit weekly study hours; edit increments revision; future week refused (API) | Pass |
| Another student's record: API 404; list 403; `/students`, `/users`, `/classes`, `/participation`, `/students/<id>` show access denied (UI) | Pass |

## 6. Security and authentication — pass

| Check | Result |
|---|---|
| Login, logout; after sign-out `/dashboard` redirects to `/login` and the old token is rejected (401) | Pass |
| Invalid credentials: generic message, same response for unknown email | Pass |
| Lockout after 5 failures, even with the right password | Pass |
| Protected routes when signed out redirect to `/login`; unknown URL shows "Page not found" | Pass |
| Role-based access (UI guards and server 403/404) | Pass |
| Password change: forced on first sign-in, old token rejected afterwards | Pass |
| Password reset: generic forgot response, reset link single-use | Pass |
| Session invalidation on deactivation (student signed out at once, 401) | Pass |
| Registration and verification: wrong password refused, token single-use | Pass |
| No password, JWT or connection string in any backend log (every run checked) | Pass |

Email: log-only. No real email was sent or claimed.

## 7. Data safety

- No test wrote to `edu_ai`. All automated runs used throwaway databases, each dropped afterwards (verified: none left over).
- After testing, `edu_ai` holds the same records as before plus **one** audit entry, `login.failed`, from a sign-in attempt in a browser against the running server (not from the tests). Failed sign-ins are audited by design and count towards the 5-attempt lockout.
- No academic records were created, changed or deleted.

## 8. Responsive and UI results

Widths: 1440×900, 1366×768, 768×1024 (tablet), 390×844 (phone). 136 page visits (admin 15 pages, teacher 10, student 9, each at 4 widths), plus sign-in, registration, forgot-password, 404 and modals.

| Item | 1440 | 1366 | 768 | 390 |
|---|---|---|---|---|
| Sidebar | persistent | persistent | hidden, opens from menu, closes | hidden, opens from menu, closes |
| Sign-in / register / forgot-password | fit | fit | fit | fit |
| Modals (Add Student, Add staff account, Add class) | fit | fit | fit | fit; footer stays visible |
| Directory and list pages (tables scroll inside their card) | pass | pass | pass | pass |
| **Dashboards** | pass | **4 px overflow** (badge) | **111–117 px overflow** | **268–487 px overflow** |
| **Student My Academic Record** | pass | pass | pass | **tab bar clipped, 165 px overflow** |
| **ML Predictions / placeholder pages** | pass | pass | pass | **24 px overflow** |

States:
- Loading: while the dashboard request is held open the skeleton (`aria-busy`) shows, then the data (pass).
- Error: a failed dashboard request shows "Could not load the dashboard" with "Try again", which recovers (pass).
- Empty states: Students, Classes, Attendance, Assignments, Examinations each show an empty-state message on an empty institution (pass).
- Form validation: empty Add Student and empty registration show field errors (pass).
- Console: **no JavaScript exceptions and no `console.error` calls** anywhere. Network errors logged by the browser: 401 for the deliberate wrong-password test and 404 for the deliberate cross-class probe (both expected), plus the 403 in B-02 (not expected).

## 9. Issues found (prioritised)

None blocks the Phase 1–6 functionality. Nothing was fixed; each needs your go-ahead.

| ID | Severity | Issue | Evidence | Recommended fix |
|---|---|---|---|---|
| B-01 | **Medium** | Dashboards (admin, teacher, student) scroll horizontally on tablet and phone; at 1366 the "Action Needed" badge pokes 4 px out of its KPI card. The overflowing elements are the "Students Needing Attention" table, activity-feed rows and the student "Recent results" table. Likely cause: dashboard `grid` containers use the implicit column and their children keep `min-width: auto`, so wide content stretches the column instead of scrolling inside the table's `overflow-x-auto` wrapper. The Phase 5/6 reports said "no horizontal scroll": that check compared with `window.innerWidth`, which under mobile emulation grows to fit overflowing content, so it could not fail. This run uses `clientWidth`. | screenshots 08–10, 19–20, 24 (horizontal scroll indicator at the bottom); `acceptance_browser_report_final.json` | Add `min-w-0` (or `grid-cols-1`) to dashboard grid items and `main`; let the KPI header badge wrap. Correct the Phase 5/6 report statement. |
| B-02 | Low | The student's My Academic Record page requests `GET /classes` (twice per visit), which students may not use, so it gets 403. The page still works (falls back to an empty list). Cause: `StudentProfilePage` calls `useClasses()` unconditionally (for the admin/teacher edit dialog). | console log, student `/my-record` at every width | Call `useClasses` only for staff. |
| B-03 | Low | Phone: My Academic Record tabs run together ("OverviewAttendance…") and the last three tabs ("Academic History", "ML Prediction", "Interventions") are clipped. | screenshot 25 | Let the tab list scroll horizontally (`overflow-x-auto`, gap between tabs). |
| B-04 | Low | Page titles are truncated with "…" at 768 and 390 on 21 page visits (e.g. "Administrator Da…", "My Academic Re…"). Breadcrumb also clipped at 768 next to the search box. | screenshots 09, 25 | Allow the title to wrap to two lines on small screens, or hide the search box below `lg`. |
| B-05 | Low (test suite) | Frontend Vitest is flaky under full parallel load: in 3 full runs, 2 had one failure each, in different tests (`dashboard.test.jsx` KPI test, `users.test.jsx` reactivate test). Each passes alone. Product behaviour is unaffected. | `vt_full1.txt`, `vt_dash.txt` | Raise those `findBy*` timeouts or run Vitest with fewer workers. |
| B-06 | Cosmetic | Settings, Risk scoring policy: labels repeat the unit, e.g. "Model outlook (max points) (points)". | screenshot 17 | Drop the duplicated "(points)". |
| B-07 | Cosmetic | Phone: on Student Directory and Users the "Add" button sits beside the search box while the filter selects take half the width, leaving empty space. | screenshot 13 | Stack the action button full-width below `sm`. |
| N-01 | Note | The top-bar search box is visible but not functional yet ("not available yet" in its label). Known, planned for later phases. | — | — |
| N-02 | Note | With no classes, the Attendance class select reads "Choose a class" with no options, and no hint to create a class first. | screenshot 06 | Optional: "No classes yet" hint. |

## 10. Not completed, or tested only indirectly

- **Teacher and student flows on the real database:** not done. There is no teacher, class or student in `edu_ai`, and creating them changes real academic data. Covered on throwaway databases instead. If you approve, I can create clearly labelled test records (e.g. department code `ZZTEST`, names prefixed `TEST`) on `edu_ai` and remove them afterwards.
- **Sign-in to the running server as your administrator:** not done; I don't have, and should not have, your password.
- **Real email delivery:** not possible; the email backend is log-only (D-02 pending).
- **Teacher/student write actions through the UI forms** (recording attendance, entering marks, study hours): verified through the API e2e suites and Phase 5 browser runs; this acceptance run only opened those pages at each width.
- **Real phones and tablets, Safari and Firefox:** not tested. All browser runs used headless Microsoft Edge with device emulation.
- **ML pages:** placeholders only (ML pending, Smart App Control).

## 11. Evidence

- Screenshots: `docs/testing/localhost-acceptance-screenshots/` (26 images, synthetic data only).
- Scripts and raw output (outside the repository): `%TEMP%\eduai_edit\` — `e2e_acceptance_browser.mjs`, `e2e_acceptance_orch.py`, `acc_*.txt`, `acceptance_browser_report_final.json`.

## 12. Waiting for approval

Nothing further will change until you decide on:
1. Whether to fix B-01 to B-07 (B-01 recommended before Phase 7, since Phase 7 adds more chart pages).
2. Whether to create labelled test records on `edu_ai` for manual teacher/student testing.
3. Whether to restore the stashed Phase 7 work (`git stash pop`) and keep or drop the three additive indexes.
