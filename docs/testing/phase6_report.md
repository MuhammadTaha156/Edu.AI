# Phase 6: Role-specific dashboards, verification report

Date: December 13, 2026. All numbers below come from runs on the development machine (Windows, Python 3.14.10, Node 26.13.1).
Scope: implementation_plan.md Revision 3, Phase 6 (FR-02), plus the two follow-ups you set at the Phase 5 gate.

## 1. Results

| Suite | Result |
|---|---|
| Backend unit and integration tests (in-memory database) | 453 passed, 37 skipped (real-MongoDB variants); 14 new |
| Real-MongoDB contract tests (throwaway database, dropped afterwards) | 64 passed, 5 skipped |
| Frontend tests (Vitest and Testing Library) | 206 passed in 19 files; 12 new |
| Frontend lint (`oxlint --deny-warnings`) | 0 errors, 0 warnings |
| Production build and `npm run verify:bundle` | builds, no chunk over Vite's 500 kB warning, no development-only code |
| Phase 6 API end to end (real uvicorn, Atlas throwaway database) | 31 / 31 |
| Phase 6 browser end to end (headless Edge; desktop, tablet and phone) | 28 / 28; 9 screenshots in `docs/testing/phase6-screenshots/` |
| Regression: Phase 3, 4 and 5 API end to end | 47 / 47, 49 / 49, 65 / 65 |
| Regression: Phase 5 browser end to end | 35 / 35 |

All test data was created through the API in throwaway databases, which were dropped afterwards. The real `edu_ai` database is
unchanged: 2 active administrators, 2 audit entries, `--check` "Up to date.", and no leftover test databases.

## 2. Dashboards

There is one endpoint, `GET /api/v1/analytics/overview`. The server decides the scope from the signed-in role:

| Role | Scope | What it returns |
|---|---|---|
| Administrator | the institution | KPIs: students, teachers, students per teacher, classes, active departments, attendance %, average performance, students needing attention (count and %); distribution of student averages in 5 brackets; per-term trend (average score and attendance); Present/Absent/Leave breakdown; department averages with the "Good" threshold as target; recent activity; attention list |
| Teacher | only classes whose `teacher_ids` contain the teacher, and the active students enrolled in them | KPIs: assigned students, classes, subjects, class performance, attendance against the target, needing attention; weekly score trend (8 weeks); subject averages; monthly attendance; attention list; activity on the teacher's classes |
| Student | only the signed-in student's linked record | Welcome card; attendance (with the month-on-month change when both months have data); assignment average and completion; examination average; predicted performance marked **pending**; monthly progress; subject averages (B-03); latest results; teacher recommendations; the Log study hours card |

Definitions, as documented in `analytics_service.py`:

- **Period:** the current term. With no current term, all records, and the page says so.
- **Attendance:** present ÷ (present + absent + leave) (D-05).
- **Performance / average marks:** examination results as a percentage of total marks.
- **Assessment charts:** the teacher's trend and subject charts and the student's progress chart combine examination results and
  assignment scores, each as a percentage of its maximum. Their titles say so.
- **"Needs attention":** an interim list (Phase 6 plan): attendance below the threshold, or average marks in the At Risk band. It is
  **not a risk level** and is labelled that way. Risk levels arrive with predictions (Phases 10 to 12).
- **Comparisons:** "vs previous term" and "vs last month" appear only when both values exist. Nothing is filled in.
- **Missing data:** values that cannot be computed are `null` and show as "—" with an explanation, never as 0.

Activity feeds come from `audit_logs`. They show the action title, actor and counts, and are built from known fields only, so
free-form metadata never reaches the screen.

## 3. Follow-ups from the Phase 5 gate

### Institution time zone

- **Setting:** a new `institution.timezone` group (an IANA name such as `Asia/Kolkata`), validated with Python `zoneinfo`.
  `tzdata` is now pinned in `requirements.txt`, because Windows has no built-in time-zone database.
- **Editing and auditing:** administrators set it in Settings under "Institution". Changes are audited, and every role can read it.
- **Effect once set:** every "today" rule uses that zone's exact date. That covers attendance and exam dates (no future dates),
  enrollment dates, the study-hours week window and the participation month window. Next week is refused on a Sunday, and
  tomorrow is refused late in the evening.
- **Until it is set:** the earlier tolerant rule stays, and Settings shows a warning.
- **Not set in the real `edu_ai`:** I did not set it there, because the institution's time zone is your decision. Set it in
  Settings before relying on study-hour submissions.
- **Tests:** unit tests at time-zone boundaries, API tests, and the Atlas and browser runs.

### Coordinated deactivation of student records and linked accounts

Investigation: the student record (`students`) and the sign-in account (`users`) are separate documents, linked by
`students.user_id` after email verification. Before this change, deactivating a record left the account able to sign in.

Implemented:

| Action | Effect on the linked account | Audit |
|---|---|---|
| Deactivate a student record (administrator) | If the linked account is active, it is deactivated through the existing Users path, so its sessions end at once. It is marked `deactivated_with_student_record`. | `user.update` from the user service, and `student.deactivate` with `linked_account: deactivated` |
| Reactivate the record | The account is reactivated **only** if it carries the marker | `student.reactivate` with `linked_account: reactivated` or `unchanged` |
| An administrator disabled the account separately | It stays disabled when the record is reactivated | `linked_account: already_inactive`, then `unchanged` |
| Any explicit account status change in Users & Teachers | Clears the marker, so the administrator's decision wins | `user.update` |
| A record with no account | No account change | `linked_account: none` |

Nothing is deleted, and every step adds its own audit entry, so history stays complete. Deactivating an account in Users &
Teachers does not deactivate the student record: academic records are kept regardless of sign-in access.

## 4. Bundle

The Phase 5 lazy routes removed Vite's 500 kB warning, and it has not come back:

| Chunk | Size |
|---|---|
| Main bundle | 449 kB (144 kB gzip) |
| Charts | 397 kB, loaded only by pages that draw charts |
| Dashboard | 25 kB |

No change was needed and the design is unchanged.

## 5. Accessibility and responsive layout

- **Screen readers:** every chart has a visually hidden table with the same values. The browser run checks that the number of
  tables matches the number of charts.
- **Labels:** KPI values are text, not images. Progress bars expose `aria-valuenow`. "View Profile" links name the student.
- **Small screens:** no page-level horizontal scroll at 390 px (phone) or 768 px (tablet). Wide tables scroll inside their card.
- **States:** a loading skeleton labelled for assistive technology, an error notice with a working retry, and an empty state for
  each panel.

## 6. Deviations from the Stitch designs (for approval)

| Design element | Implemented | Reason |
|---|---|---|
| "Students At Risk", risk level column (High/Critical) | "Students Needing Attention" with reason badges (Low attendance, At Risk marks) | No predictions exist (ML pending), and risk levels must not be invented. Per the plan, this interim list is not a risk level. |
| "Predicted Performance 82/100 · Low Risk · Sample Demo Data" | "Predicted Performance — · Pending" | No trained model exists. |
| Attendance "Late Arrivals / Excused / Unexcused" | Present / Absent / Leave | The approved statuses. |
| "GPA" in the semester trend | Average examination score and attendance per term | No grading scale (D-06). |
| Student "+1.4% compared to last month", admin "+3.2% vs last term" | Shown only when both values exist; otherwise a plain helper line | No comparison is fabricated. |
| Distribution "grade bracket" | Brackets of student average marks | Same five ranges, no letter grades. |
| Teacher "18 hrs/wk" on the classes card | Number of subjects taught | Teaching hours are not recorded anywhere. |
| "View all 94" links | "Showing x of y" | No page lists exactly this set yet (the At-Risk page is Phase 12). |
| Teacher Recommendations cards with text | Real interventions shared with the student; an empty state until Phase 12 writes any | No fabricated notes. |

## 7. Defects found and fixed during verification

- **Header wording:** the dashboard header said "for the current academic term" and then "No term is current" when no term was
  set. The wording now depends on the case.
- **Admin KPI row:** wrapped into two rows at 1440 px. It is now one row of six, as designed.
- **Student assignment card:** said "0 of 1 on time" when no submission time was recorded. It now says how many are graded and
  mentions late work only when it is known.
- **Older frontend tests:** they rendered the dashboard without a mock. The Phase 5 network guard caught all of them; they now
  use dashboard fixtures.

## 8. Known limits

- The administrator overview computes per-student figures for all active students in the period, using three aggregation queries.
  Phase 7 measures response times on a seeded dataset of at least 2,000 students, per the plan.
- The study-hours dashboard test failed once in about 15 full runs under parallel load, because the chart chunk loads slowly the
  first time. Its wait is now 10 s; the following 10 runs were clean.
- ML remains pending (Smart App Control). Email remains log-only (D-02).

## 9. Files

**Backend, new:** `app/services/analytics_service.py`, `app/routers/analytics.py`,
`tests/integration/test_dashboards.py`, `tests/integration/test_timezone_and_deactivation.py`.

**Backend, changed:**
- Settings: `app/schemas/settings.py` and `app/services/settings_service.py` (institution time zone); `app/services/metrics.py` (`today_range`).
- Date rules now use the institution calendar: the attendance, academic records, engagement and students services.
- Coordinated deactivation: `app/services/students_service.py` and `app/services/user_service.py`.
- Repositories: `app/repositories/base.py`, `mongo.py`, `container.py` (audit `recent()`, interventions repository).
- `app/main.py`, `requirements.txt` (tzdata), `tests/fakes.py`.
- Updated tests: `test_settings_audit.py`, `test_engagement.py`.

**Frontend, new:**
- `src/api/analytics.js`
- `src/features/dashboard/` (DashboardPage, AdminDashboard, TeacherDashboard, StudentDashboard, DashboardParts, dashboardFormat, dashboard.test)
- `src/tests/dashboardFixtures.js`

**Frontend, changed:**
- `src/app/router.jsx`
- `src/features/settings/SettingsPage.jsx` (Institution card)
- `src/features/students/StudentDirectoryPage.jsx` (deactivation text)
- Tests: `guards.test.jsx`, `auth.test.jsx`, `engagement.test.jsx`, `settings.test.jsx`

**Frontend, removed:** `src/features/shared/DashboardPage.jsx`, the Phase 5 stand-in.
