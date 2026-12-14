# Edu.AI

**AI-Powered Student Performance Prediction and Academic Analytics Platform**

Edu.AI is a web platform for universities and colleges. It brings student records, attendance, assignments, examination results and engagement data into one place, shows them on role-specific dashboards, and is being built towards machine-learning predictions of student performance with explanations. It is a university final year project (FYP).

| | |
|---|---|
| Status | Phases 1–6 of 16 complete. Phase 7 (Academic Analytics) not started. Machine learning pending (see [Current Limitations](#17-current-limitations)). |
| Frontend | React 19 + Vite 8 + Tailwind CSS 4 |
| Backend | FastAPI on Python 3.14, async PyMongo |
| Database | MongoDB Atlas (16 collections) |
| Requirements | [`PRD.MD`](PRD.MD) |
| Implementation plan | [`implementation_plan.md`](implementation_plan.md) (Revision 3) |
| UI reference | [`design-preference/`](design-preference/) (Google Stitch export, read-only) |
| Test reports | [`docs/testing/`](docs/testing/) |

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement](#2-problem-statement)
3. [Proposed Solution](#3-proposed-solution)
4. [Main Objectives](#4-main-objectives)
5. [User Roles and Permissions](#5-user-roles-and-permissions)
6. [Features and Modules](#6-features-and-modules)
7. [How the System Works](#7-how-the-system-works)
8. [System Architecture](#8-system-architecture)
9. [Technology Stack](#9-technology-stack)
10. [Database Design](#10-database-design)
11. [Project Folder Structure](#11-project-folder-structure)
12. [API Documentation](#12-api-documentation)
13. [Installation and Setup (Windows 10)](#13-installation-and-setup-windows-10)
14. [Local Development](#14-local-development)
15. [Testing](#15-testing)
16. [Security](#16-security)
17. [Current Limitations](#17-current-limitations)
18. [Development Roadmap](#18-development-roadmap)
19. [Contribution Guidelines](#19-contribution-guidelines)
20. [License and Project Information](#20-license-and-project-information)

---

## 1. Project Overview

### What Edu.AI is

Edu.AI is a role-based academic management and analytics platform. Administrators set up the institution (departments, subjects, academic terms, classes, teachers and students). Teachers record attendance, assignment marks, examination results and class participation for the classes assigned to them. Students see their own records, progress and dashboards, and report their weekly study hours.

On top of these records, the platform computes dashboards (attendance percentages, average marks, performance distributions, students needing attention). Later phases add academic analytics charts, machine-learning predictions of expected performance, explanations of those predictions (SHAP), an early-warning list and an intervention workflow.

### Purpose and vision

From the PRD: to turn student academic data into meaningful insights so that institutions can **identify learning difficulties early** and support better academic outcomes.

### Target users

- Universities, colleges and other educational institutions
- Academic administrators
- Teachers and lecturers
- Students

### Why it is needed

Institutions already collect attendance, marks, assignments and participation, but often in separate sheets and systems. Struggling students are frequently noticed only after final results. Edu.AI keeps the data in one database with role-based access, computes figures directly from stored records, and (once the ML phases are complete) will estimate expected performance before final examinations.

---

## 2. Problem Statement

| Problem | What happens today |
|---|---|
| **Manual performance tracking** | Teachers compute averages and trends by hand or in spreadsheets, which is slow and error-prone. |
| **Scattered academic records** | Attendance, assignment marks and examination results live in different files or systems, so no one sees the whole picture of a student. |
| **Difficult attendance monitoring** | Attendance percentages per student, subject and term are hard to keep current, so low attendance is noticed late. |
| **Late identification of struggling students** | Declining performance often becomes visible only when final results are published, when it is too late to help. |
| **No centralised academic analytics** | Institution-, department- and class-level comparisons need manual consolidation. |
| **Limited data-driven decisions** | Without consolidated, trustworthy figures, interventions rely on intuition rather than evidence. |

---

## 3. Proposed Solution

Edu.AI addresses these problems with one centralised platform:

- **One source of truth.** All academic data is stored in MongoDB with validators and indexes. Every dashboard figure is computed from stored records by aggregation pipelines. Nothing is estimated or hard-coded, and missing data is shown as "no data", never as 0.
- **Role-based access.** Administrators see the institution, teachers see only their assigned classes, students see only their own record. The server enforces this; the user interface only reflects it.
- **Continuous monitoring.** Attendance percentages, average marks, performance categories (At Risk / Average / Good) and a "needs attention" list are available at any time, not only after final examinations.
- **Analytics and prediction (upcoming and planned).** Academic analytics charts (Phase 7), then machine-learning predictions with explanations (Phases 8–11) and an early-warning and intervention workflow (Phase 12).

---

## 4. Main Objectives

**Technical objectives**

- A secure web application with JWT authentication, bcrypt password hashing and role-based authorisation.
- A documented REST API (FastAPI, OpenAPI docs at `/docs` in development).
- A MongoDB schema of 16 collections with indexes and JSON-schema validators.
- A responsive React interface based on the approved Stitch designs.
- Automated tests at unit, integration, contract (real MongoDB) and browser level.
- Machine-learning models (regression and classification, four algorithms each) integrated behind the API, with SHAP explanations. *(Planned.)*

**Academic objectives (from the PRD)**

- Manage student information and academic records.
- Monitor attendance, assignments and examination results.
- Predict academic performance and compare multiple ML algorithms.
- Classify students by predicted performance and identify risk factors.
- Produce explainable prediction results.
- Provide interactive analytics dashboards, bulk import (CSV/Excel) and reports.

---

## 5. User Roles and Permissions

There are three roles: `admin`, `teacher` and `student`. There is **no public registration with a role**. The first administrator is created with a command-line script; administrators create teacher and administrator accounts; students register themselves against an existing student record.

### Administrator (Super Admin)

| Area | Can do |
|---|---|
| Accounts | Create teacher and administrator accounts (a one-time temporary password is generated and must be changed at first sign-in); edit, deactivate and reactivate accounts. |
| Academic structure | Create and manage departments, subjects, academic terms (one current term) and classes (teachers and subjects assigned). |
| Students | Create, edit, deactivate and reactivate student records (the Student ID is generated). Deactivating a record also deactivates the linked account. |
| Records | View all attendance, assignments and examination results; correct examination marks and engagement values. Administrators do **not** record attendance. |
| Dashboards | Institution-wide dashboard: KPIs, performance distribution, semester trend, department performance, attendance breakdown, activity feed, students needing attention. |
| Settings | Category thresholds, attendance thresholds, risk policy (stored for later ML phases), engagement rules, institution time zone. |
| Audit | Read the audit log of all changes. |

### Teacher

| Area | Can do |
|---|---|
| Classes | See only the classes they are assigned to, their rosters and the profiles of students currently in those classes. |
| Students | Create student records in their own classes. |
| Attendance | Record Present / Absent / Leave per class, subject and date (re-saving a day updates it; future dates are refused). |
| Assignments | Create assignments and enter marks (only the creator edits an assignment). |
| Examinations | Enter examination results, add late results and correct marks. |
| Participation | Record a monthly 0–100 participation score per student and subject. |
| Dashboard | Teacher dashboard for their classes only. |
| Not allowed | Other teachers' classes and students (the API answers 404, as if they did not exist); user management; settings changes; audit log. |

### Student

| Area | Can do |
|---|---|
| Account | Register with Student ID + registered email + password; sign in; change password; reset a forgotten password. |
| Own record | Profile, attendance, assignments, examination results and academic history (read-only). |
| Dashboard | Personal dashboard: attendance, assignment completion, examination average, progress, subject-wise performance, recent results. |
| Study hours | Report weekly study hours (editable; each edit increments a revision). |
| Not allowed | Any other student's data (404), staff pages (access-denied page), changing official records. |

---

## 6. Features and Modules

Legend: ✅ **Implemented** · 🔜 **Upcoming** (next phase, not started) · 📋 **Planned** (later phases)

| Module | Status | Phase | Summary |
|---|---|---|---|
| Authentication and RBAC | ✅ | 3 | Sign in/out, JWT sessions, change and reset password, lockout, rate limits, route guards. |
| Student registration | ✅ | 3 (updated) | Student ID + registered email + password; account active at once. |
| Teacher and user management | ✅ | 3–4 | Staff accounts with temporary passwords, teacher department profile, deactivate/reactivate. |
| Department management | ✅ | 4 | Create, edit, deactivate; unique name and code. |
| Subject management | ✅ | 4 | Code, name, department, credit hours (steps of 0.5). |
| Academic terms | ✅ | 4 | Fall / Spring / Summer per academic year; at most one current term (database-enforced). |
| Class management | ✅ | 4 | Class name, section, semester, year, teachers and subjects. |
| Student management | ✅ | 5 | Directory with search and filters, profile, generated Student ID (`STU-YYYY-NNNN`). |
| Attendance management | ✅ | 5 | Daily sheets per class/subject; per-student and per-class summaries. |
| Assignment management | ✅ | 5 | Assignments with embedded scores, submission and grading status. |
| Examination management | ✅ | 5 | Exam sessions (quiz, midterm, final, previous) with per-student results and corrections. |
| Academic records and history | ✅ | 5 | Per-term, per-subject history for each student. |
| Study hours | ✅ | 5 | Weekly self-report by students (D-03). |
| Student participation | ✅ | 5 | Monthly teacher observation, 0–100 (D-03). |
| Admin dashboard | ✅ | 6 | Institution KPIs and charts from real data. |
| Teacher dashboard | ✅ | 6 | Assigned classes only. |
| Student dashboard | ✅ | 6 | Own record only; prediction shown as "Pending". |
| Settings and audit log | ✅ | 4–6 | Thresholds, risk policy (stored), engagement rules, institution time zone; audit log. |
| Academic analytics | 🔜 | 7 | Performance distribution, subject comparison, attendance vs performance, assignment vs exam trends, semester trends, filters. The page is a placeholder today. |
| Dataset, preprocessing, EDA | 📋 | 8 | Verified dataset, feature contract. |
| ML performance prediction | 📋 | 9–10 | Regression and classification; four algorithms each; served through the API. **Not operational.** |
| Explainable AI (SHAP) | 📋 | 11 | Per-prediction factor contributions, history, model metrics. **Not operational.** |
| Early warning and interventions | 📋 | 12 | At-risk list by risk level, intervention workflow, notifications. |
| Import, export and reports | 📋 | 13 | CSV/Excel import with validation; PDF/CSV reports. |
| Global search, notifications page | 📋 | 12–14 | The top-bar search box is visible but not yet functional. |

### Implemented module details

**Authentication and RBAC.** Email + password sign-in returns a 60-minute JWT (configurable). The frontend keeps the token in session storage ("Remember me" uses local storage), sends it as a Bearer header, and signs the user out on a 401. Each page route declares its allowed roles; the backend checks the role and the data scope on every request.

**Student registration.** A student enters their Student ID, registered email, password and confirmation. The backend checks that the Student ID exists, the email is the one stored on the same student record, the record is active, and the record has no account yet. If all checks pass, it creates the account with a bcrypt hash, links it to the student record, activates it and writes a `register.created` audit entry. The page then shows *"Registration successful! You can now sign in."* on the Sign In page with the email filled in. There is no email verification step, and every failed check returns the same generic message.

**Academic structure.** Departments, subjects, terms and classes follow referential rules: an inactive department cannot get new subjects, a class needs a term for its academic year, and newly assigned teachers must be active. Duplicates (case-insensitive) answer 409.

**Records.** Attendance has one record per student, subject and day (unique index). Assignments embed their scores (`scores[]`). Examination results share an `exam_group_id` per session. Engagement values (study hours, participation) store period, source and revision.

**Definitions used everywhere.** Attendance % = present / (present + absent + leave) × 100; leave counts as a held class that was not attended (D-05). Average marks = mean of marks obtained / total marks × 100 over examination results. Category: below `at_risk_below` (default 50) → *At Risk*; from `good_from` (default 70) → *Good*; otherwise *Average*. "Needs attention" is an interim rule (low attendance or At Risk marks), **not** an ML risk level.

---

## 7. How the System Works

```mermaid
flowchart LR
    A[Administrator] -->|1. creates| S[Departments, subjects,<br/>terms, classes]
    A -->|2. creates| T[Teacher accounts]
    A -->|2. creates| R[Student records<br/>Student ID generated]
    R -->|3. registers with<br/>Student ID + email| SA[Student account]
    T -->|4. records| D[Attendance, assignments,<br/>exam results, participation]
    SA -->|5. reports| H[Weekly study hours]
    D --> DB[(MongoDB)]
    H --> DB
    DB -->|6. aggregation| DASH[Role dashboards]
    DB -.->|7. planned| ML[ML prediction + SHAP<br/>Phases 8-11]
```

1. **The administrator builds the academic structure**: departments, subjects, academic terms (marking one as current) and classes with their teachers and subjects.
2. **The administrator creates people**: teacher accounts (with a one-time temporary password) and student records. Each student record gets a generated Student ID such as `STU-2026-0001` and holds the student's registered email.
3. **Students create their accounts** on the Register page with that Student ID and email. The account is active immediately and linked to the record.
4. **Teachers manage their assigned classes**: daily attendance per subject, assignments and marks, examination results and monthly participation.
5. **Students use their own area**: dashboard, academic record and history, attendance, assignment and exam results, and weekly study hours.
6. **Dashboards aggregate the records** for the current term (or all records if no term is current), scoped by role.
7. **Planned:** ML models trained on a verified dataset will predict expected marks and a performance category, explain each prediction with SHAP, and feed an early-warning list and intervention workflow. None of this is operational yet.

---

## 8. System Architecture

```mermaid
flowchart TB
    subgraph Browser
        UI["React 19 SPA (Vite)<br/>React Router · Tailwind · Recharts"]
    end
    subgraph Backend["FastAPI backend (Python 3.14, Uvicorn)"]
        MW["Middleware: CORS, security headers"]
        AUTH["Auth layer: JWT (HS256), revocation check,<br/>role and scope checks"]
        RT["Routers: auth, users, academic, settings,<br/>students, records, analytics, health"]
        SV["Services: business rules, metrics,<br/>scope, audit"]
        RP["Repositories: async PyMongo,<br/>aggregation pipelines"]
        MLL["ML layer (planned, Phase 10):<br/>model loader, inference, SHAP"]
    end
    DB[("MongoDB Atlas<br/>16 collections")]
    ART[["ml/artifacts (planned)"]]
    UI -- "HTTPS JSON /api/v1 + Bearer token (Axios)" --> MW
    MW --> AUTH --> RT --> SV --> RP --> DB
    SV -.-> MLL -.-> ART
```

| Layer | Responsibility |
|---|---|
| **Frontend** (`frontend/`) | Single-page application. Pages are lazy-loaded per route. Axios client in `src/api/` maps the standard error envelope to `ApiError`. Route guards (`src/app/guards.jsx`) handle signed-out, password-change-required and role checks. Charts use Recharts with a screen-reader table for each chart. |
| **API layer** (`backend/app/routers/`) | HTTP endpoints, request validation with Pydantic (extra fields rejected), dependency-injected current user and role checks. |
| **Authentication** (`app/core/security.py`, `app/core/deps.py`, `app/services/auth_service.py`) | Token issue and validation, revocation list, session invalidation, lockout and rate limiting. |
| **Services** (`backend/app/services/`) | Business rules: scoping (`scope.py`), calculation rules (`metrics.py`), audit writes, dashboard aggregation (`analytics_service.py`). |
| **Repositories** (`backend/app/repositories/`) | All database access. Statistics are aggregation pipelines starting with `$match` on indexed fields. The same code runs against an in-memory database in tests. |
| **Database** | MongoDB Atlas. Schema, indexes and validators in `backend/app/db/indexes.py`, applied by `scripts/create_indexes.py`. |
| **ML layer** (planned) | `ml/` for offline training (Phases 8–9); `backend/app/ml/` for loading artifacts and inference (Phase 10). |

API communication: the frontend calls `VITE_API_BASE_URL` (default `http://localhost:8000`) under `/api/v1`. Every response uses JSON; errors use `{"error": {"code", "message", "details"}}`.

---

## 9. Technology Stack

Versions come from `frontend/package.json` (minimum versions, `^`) and `backend/requirements*.txt` (pinned). Tool versions are those of the development machine.

### Frontend

| Technology | Version | Use |
|---|---|---|
| JavaScript (ES modules, JSX) | — | Language (no TypeScript) |
| React / React DOM | ^19.3.1 | UI library |
| Vite | ^8.4.0 | Dev server and build (`@vitejs/plugin-react` ^6.3.0) |
| Tailwind CSS | ^4.3.5 | Styling (`@tailwindcss/vite` ^4.3.5), design tokens from the Stitch export |
| React Router DOM | ^7.18.7 | Routing and route guards |
| Axios | ^1.22.0 | HTTP client |
| Recharts | ^3.11.3 | Charts |
| Lucide React | ^1.91.0 | Icons |
| @fontsource-variable/inter | ^5.3.2 | Self-hosted Inter font (no CDN) |
| Vitest | ^5.1.2 | Unit and component tests (jsdom ^31.2.0) |
| Testing Library | react ^16.3.3, user-event ^14.6.15, jest-dom ^8.0.0 | Component testing |
| oxlint | ^1.94.0 | Linting |
| Node.js / npm | 26.13.1 / 11.20.0 | Runtime used in development |

### Backend

| Technology | Version | Use |
|---|---|---|
| Python | 3.14.10 | Language (virtual environment `backend/venv`) |
| FastAPI | 0.168.0 | Web framework |
| Pydantic / pydantic-settings | 2.14.4 / 2.16.4 | Validation and configuration |
| Uvicorn | 0.56.0 | ASGI server |
| PyMongo (async API) | 4.20.3 | MongoDB driver (`AsyncMongoClient`) |
| MongoDB Atlas | — | Hosted database |
| PyJWT | 2.15.1 | JWT (HS256) |
| bcrypt | 5.1.0 | Password hashing |
| tzdata | 2026.6 | Time-zone data for the institution time zone |
| pytest / pytest-asyncio / httpx | 9.2.0 / 1.5.0 / 0.29.0 | Tests (`requirements-dev.txt`) |

### Machine learning (configured, pending)

Listed in `backend/requirements-ml.txt`, which is **not** part of the normal setup.

| Package | Version | Status on the development machine |
|---|---|---|
| NumPy | 2.5.5 | Imports and works |
| SciPy | 1.18.1 | Imports and works |
| Pandas | 3.1.2 | Imports and works |
| Joblib | 1.6.0 | Imports and works |
| scikit-learn | 1.10.0 | **Blocked**: Windows Smart App Control rejects one of its compiled modules |
| SHAP | 0.54.1 | **Blocked** (depends on scikit-learn) |

Details: [`docs/testing/environment_check.md`](docs/testing/environment_check.md). Smart App Control is deliberately left enabled.

---

## 10. Database Design

The schema has **16 collections** (decision D-18), defined in [`backend/app/db/indexes.py`](backend/app/db/indexes.py). `scripts/create_indexes.py` creates missing collections, indexes and validators. It is additive and idempotent and never changes documents. There is no seed or demo-data script.

| Collection | Purpose | Used from |
|---|---|---|
| `users` | Accounts: name, email, bcrypt hash, role, account status, lockout counters, password-reset token hash, `tokens_valid_after`. | Phase 3 |
| `revoked_tokens` | JWT IDs revoked at sign-out; removed automatically when they expire (TTL index). | Phase 3 |
| `departments` | Name, code, status, optional head. | Phase 4 |
| `subjects` | Code, name, department, credit hours, status. | Phase 4 |
| `academic_terms` | Academic year, term (Fall/Spring/Summer), label, start and end dates, `is_current`. | Phase 4 |
| `classes` | Class name, section, department, semester, academic year, `teacher_ids`, `subject_ids`, status. | Phase 4 |
| `students` | Student record: generated `student_code`, name, registered email, department, class, programme, semester, enrolment date, status, linked `user_id`. | Phase 5 (linking from Phase 3) |
| `attendance` | One document per student, subject and date: status present/absent/leave, class, term, who recorded it. | Phase 5 |
| `assignments` | Assignment with maximum marks, deadline, term and embedded `scores[]` (student, marks, submitted, graded). | Phase 5 |
| `academic_records` | Examination results: student, subject, class, term, exam type and title, date, `exam_group_id`, marks and total. | Phase 5 |
| `student_engagement` | Study hours (weekly, student self-report) and participation (monthly, teacher observation): value, period, source, revision. | Phase 5 |
| `predictions` | ML predictions with feature snapshot, model version and risk fields. Empty until Phase 10. | Phase 10 |
| `interventions` | Teacher interventions and follow-ups. Empty until Phase 12. | Phase 12 |
| `notifications` | In-app notifications (expire after 180 days, TTL index). | Phase 12 |
| `audit_logs` | Who did what, when, from which IP (no passwords or tokens). | Phase 3 |
| `system_settings` | One document (`_id: "global"`): category thresholds, attendance thresholds, risk policy (versioned), engagement rules, institution time zone. | Phase 4 |

### Relationships

```mermaid
erDiagram
    departments ||--o{ subjects : has
    departments ||--o{ classes : has
    academic_terms ||--o{ attendance : "term_id"
    classes }o--o{ users : "teacher_ids"
    classes }o--o{ subjects : "subject_ids"
    classes ||--o{ students : "class_id"
    students |o--o| users : "user_id (student account)"
    students ||--o{ attendance : has
    students ||--o{ academic_records : has
    students ||--o{ student_engagement : has
    classes ||--o{ assignments : has
    assignments ||--o{ scores : "embedded scores[]"
    students ||--o{ predictions : "planned"
    students ||--o{ interventions : "planned"
```

### Indexing strategy

- **Uniqueness enforced by the database:** user email; department name and code; subject code; term per year; at most one current term (partial unique index); class name + section + year; Student ID; student email; one account per student record (partial unique `user_id`); one attendance record per student, subject and day; one result per student per exam session; one engagement value per student, metric, period, class and subject; reset-token hash.
- **Query indexes** for the main access paths: classes by teacher, department and subject; students by class and status, by department and semester, and a text index on name and Student ID; attendance by class/subject/date and student/term; assignments by class and deadline, subject and scored student; exam records by class and session, student/subject/year and subject/year; audit log by time, actor and entity.
- **TTL indexes:** `revoked_tokens` (at token expiry) and `notifications` (180 days).
- **Validators** (`$jsonSchema`) on departments, subjects, academic_terms, classes, students, attendance, assignments, academic_records, student_engagement and system_settings. They reject malformed documents written outside the API, for example a status other than present/absent/leave or a Student ID not in `STU-YYYY-NNNN` form.

---

## 11. Project Folder Structure

```
Edu.AI/
├── backend/                      FastAPI application
│   ├── app/
│   │   ├── core/                 config, security (JWT, bcrypt), auth policy, deps, errors, rate limiter, logging
│   │   ├── db/                   MongoDB client; indexes.py = collections, indexes, validators
│   │   ├── repositories/         data access (users, students, records, generic CollectionRepository)
│   │   ├── routers/              HTTP endpoints: auth, users, academic, settings, students, records, analytics, health
│   │   ├── schemas/              Pydantic request/response models
│   │   ├── services/             business rules (auth, users, academic, students, attendance, assignments,
│   │   │                         academic records, engagement, analytics, metrics, scope, settings, audit)
│   │   ├── utils/                email backend (log-only) and email templates
│   │   └── main.py               application factory (create_app)
│   ├── scripts/
│   │   ├── check_env.py          environment report (versions, packages)
│   │   ├── check_config.py       validates configuration; --ping tests the database (prints no secrets)
│   │   ├── create_indexes.py     applies the schema (--check = read-only report)
│   │   └── create_admin.py       creates the first administrator (hidden password prompt)
│   ├── tests/                    unit/, integration/, real-MongoDB contract tests, in-memory DB and fakes
│   ├── requirements.txt          runtime dependencies (non-ML)
│   ├── requirements-dev.txt      + test tools
│   ├── requirements-ml.txt       ML dependencies (pending, not installed by default)
│   ├── pytest.ini
│   └── .env.example              configuration template (copy to .env; never commit .env)
├── frontend/                     React + Vite application
│   ├── src/
│   │   ├── api/                  Axios client and one module per API area
│   │   ├── app/                  router, navigation table (roles, phases), route guards
│   │   ├── components/           ui/ (buttons, inputs, tables, modals…), layout/ (shell, sidebar, top bar), charts/
│   │   ├── features/             one folder per screen area: auth, dashboard, students, structure, attendance,
│   │   │                         assessments, engagement, records, users, settings, shared, dev (dev-only gallery)
│   │   ├── hooks/, lib/          shared hooks and helpers
│   │   └── tests/                test setup and helpers (a network guard fails any unmocked request)
│   ├── scripts/verify-prod-bundle.mjs   checks that no development-only code is in dist/
│   ├── package.json
│   └── .env.example              VITE_API_BASE_URL
├── ml/                           offline ML workspace (data/, notebooks/, src/, artifacts/, reports/, tests/); pending
├── docs/
│   ├── testing/                  environment check, phase reports, acceptance report, screenshots
│   ├── ui-notes.md               UI decisions and deviations from the Stitch designs
│   └── api/, architecture/, ml/, user-guide/   placeholders filled in later phases
├── design-preference/            Google Stitch export: one folder per screen (code.html + screen.png); read-only
├── PRD.MD                        product requirements
├── implementation_plan.md        16-phase plan, decisions register, API and data design
└── README.md
```

---

## 12. API Documentation

- **Base URL:** `http://localhost:8000` in development. All application endpoints are under `/api/v1`.
- **Interactive docs:** `http://localhost:8000/docs` (Swagger UI) and `/openapi.json`, disabled when `APP_ENV=production`.
- **Authentication:** `Authorization: Bearer <access_token>` from `POST /api/v1/auth/login`.
- **Errors:** `{"error": {"code": "NOT_FOUND", "message": "...", "details": [...]}}`. Validation errors are 422 with `details[].field`.
- **Scope rule:** data outside the caller's scope answers **404** (not 403), so a teacher cannot probe for other classes' students. Actions the role may never perform answer **403**.

The tables list every route registered by `backend/app/routers/`.

### Health and authentication

| Method | Path | Access | Description |
|---|---|---|---|
| GET | `/health` | Public | Service, database and model status |
| POST | `/api/v1/auth/register` | Public | Student registration: 201 on success; 400 `REGISTRATION_FAILED` (generic) otherwise |
| POST | `/api/v1/auth/login` | Public | Returns an access token and the user |
| POST | `/api/v1/auth/logout` | Signed in | Revokes the presented token |
| GET, PATCH | `/api/v1/auth/me` | Signed in | Own account; update name and phone |
| POST | `/api/v1/auth/change-password` | Signed in | Returns a new token; older tokens stop working |
| POST | `/api/v1/auth/forgot-password` | Public | Generic response; reset link is logged (log-only email) |
| POST | `/api/v1/auth/reset-password` | Public | One-time token, 30 minutes |

### Users (administrators only)

| Method | Path | Description |
|---|---|---|
| GET, POST | `/api/v1/users` | List with filters; create teacher or admin (temporary password returned once) |
| GET, PATCH | `/api/v1/users/{user_id}` | Read; update (role, status, profile) |
| DELETE | `/api/v1/users/{user_id}` | Soft delete: deactivates and invalidates sessions |

### Academic structure

| Method | Path | Access |
|---|---|---|
| GET, POST | `/api/v1/departments` | Read: staff · Write: admin |
| PATCH | `/api/v1/departments/{department_id}` | Admin |
| GET, POST | `/api/v1/subjects` | Read: staff · Write: admin |
| PATCH | `/api/v1/subjects/{subject_id}` | Admin |
| GET, POST | `/api/v1/terms` | Read: signed in · Write: admin |
| PATCH | `/api/v1/terms/{term_id}` | Admin |
| GET, POST | `/api/v1/classes` | Read: admin, or a teacher's own classes · Write: admin |
| GET, PATCH | `/api/v1/classes/{class_id}` | Read: admin or assigned teacher · Write: admin |

### Students

| Method | Path | Access |
|---|---|---|
| GET, POST | `/api/v1/students` | Admin; teacher for own classes |
| GET, PATCH | `/api/v1/students/{student_id}` | Admin; teacher of the student's class; the student (`me`) for reading |
| DELETE | `/api/v1/students/{student_id}` | Admin (soft delete; records are kept) |
| GET | `/api/v1/students/{student_id}/history` | Same as reading the student |
| GET | `/api/v1/classes/{class_id}/students` | Roster: admin or assigned teacher |

`{student_id}` can be `me` for the signed-in student.

### Academic records

| Method | Path | Description |
|---|---|---|
| POST, GET | `/api/v1/attendance` | Save a day's sheet (assigned teacher) · list records |
| GET | `/api/v1/attendance/class-summary` | Class summary (day, 30 days, students below threshold) |
| GET | `/api/v1/attendance/student/{student_id}` | A student's attendance records |
| GET | `/api/v1/attendance/summary/{student_id}` | Attendance % overall and per subject |
| POST, GET | `/api/v1/assignments` | Create (teacher) · list |
| GET, PATCH | `/api/v1/assignments/{assignment_id}` | Read · edit (creator only) |
| PUT | `/api/v1/assignments/{assignment_id}/scores` | Enter or update marks |
| GET | `/api/v1/assignments/student/{student_id}` | A student's assignments and scores |
| POST, GET | `/api/v1/academic-records` | Enter exam results (teacher) · list results |
| GET | `/api/v1/academic-records/exams` | Exam sessions with averages |
| GET | `/api/v1/academic-records/exams/{exam_group_id}` | One session with its results |
| PUT | `/api/v1/academic-records/exams/{exam_group_id}/records` | Add results to a session |
| PATCH | `/api/v1/academic-records/{record_id}` | Correct a mark (teacher or admin) |
| GET | `/api/v1/academic-records/student/{student_id}` | A student's results |
| PUT | `/api/v1/engagement/study-hours` | Student reports weekly study hours |
| GET | `/api/v1/engagement/study-hours/{student_id}` | Study-hours history |
| PUT, GET | `/api/v1/engagement/participation` | Teacher records / reads monthly participation |
| PATCH | `/api/v1/engagement/{record_id}` | Administrator correction |

### Settings, audit and analytics

| Method | Path | Access |
|---|---|---|
| GET | `/api/v1/settings` | Admin: full settings · others: public view (thresholds, current term) |
| PATCH | `/api/v1/settings` | Admin |
| GET | `/api/v1/audit-logs` | Admin |
| GET | `/api/v1/analytics/overview` | Role dashboard (scope decided by the server) |

Planned endpoint groups (analytics charts, predictions, at-risk students, interventions, notifications, import and reports) are specified in `implementation_plan.md` section 10 and do **not** exist yet.

### Example

```powershell
# sign in (PowerShell)
$body = @{ email = "you@institution.edu"; password = "<your password>" } | ConvertTo-Json
$login = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/login -ContentType "application/json" -Body $body
# call an authenticated endpoint
Invoke-RestMethod -Uri http://localhost:8000/api/v1/auth/me -Headers @{ Authorization = "Bearer $($login.access_token)" }
```

---

## 13. Installation and Setup (Windows 10)

### Prerequisites

| Tool | Version used | Notes |
|---|---|---|
| Git | any recent | |
| Python | 3.14 (3.14.10 used) | Install from python.org; tick "Add python.exe to PATH" |
| Node.js | 26.13.1 used (with npm 11.20.0) | |
| MongoDB Atlas account | — | A cluster and a database user |
| Browser | Chrome or Edge | |

### 1. Clone the repository

```powershell
git clone https://github.com/MuhammadTaha156/Edu.AI.git
cd Edu.AI
```

### 2. Backend virtual environment and dependencies

```powershell
cd backend
python -m venv venv
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-dev.txt
```

`--only-binary=:all:` installs prebuilt wheels only, so nothing is compiled. Do **not** install `requirements-ml.txt` for normal use (see [Current Limitations](#17-current-limitations)).

### 3. MongoDB Atlas

1. Create a cluster in MongoDB Atlas.
2. *Database Access*: create a database user with a strong password.
3. *Network Access*: add your current IP address.
4. *Connect → Drivers*: copy the `mongodb+srv://...` connection string.

### 4. Backend environment variables

```powershell
copy .env.example .env
notepad .env
```

Fill in at least:

| Variable | Value |
|---|---|
| `MONGODB_URI` | Your Atlas connection string (the older name `MONGODB_URL` also works) |
| `DB_NAME` | Database name, e.g. `edu_ai` (the older name `DATABASE_NAME` also works) |
| `JWT_SECRET` | 32+ random characters (the older name `SECRET_KEY` also works). Generate: `venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"` |

Defaults for the rest are in `.env.example` (CORS for `http://localhost:5173`, 60-minute tokens, bcrypt cost 12, `EMAIL_BACKEND=log`). **Never commit `.env`**; it is listed in `.gitignore`.

Check the configuration and the database connection (prints no secrets):

```powershell
venv\Scripts\python.exe scripts\check_config.py --ping
```

### 5. Create the database schema

```powershell
venv\Scripts\python.exe scripts\create_indexes.py --check   # read-only report
venv\Scripts\python.exe scripts\create_indexes.py           # creates missing collections, indexes and validators
```

### 6. Create the first administrator

```powershell
venv\Scripts\python.exe scripts\create_admin.py --email you@institution.edu --name "Your Name"
```

The script asks for the password with a hidden prompt and never prints it.

### 7. Frontend dependencies and configuration

```powershell
cd ..\frontend
npm install
copy .env.example .env.local    # optional: only needed if the API is not at http://localhost:8000
```

### 8. Start the backend and the frontend

Use two PowerShell windows:

```powershell
# window 1
cd backend
venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --port 8000
```

```powershell
# window 2
cd frontend
npm run dev
```

Open **http://localhost:5173** and sign in with the administrator account. Then go to **Settings → Institution** and set the institution time zone (until it is set, any date that is "today" somewhere in the world counts as today).

---

## 14. Local Development

| What | URL |
|---|---|
| Web application | http://localhost:5173 |
| API | http://localhost:8000 |
| Health check | http://localhost:8000/health |
| API docs (Swagger) | http://localhost:8000/docs |

**A typical first walk-through**

1. Sign in as the administrator.
2. *Classes*: create a department, subjects, an academic term (mark it current) and a class.
3. *Users & Teachers*: add a teacher; give the teacher the temporary password shown once. They must change it at first sign-in.
4. Assign the teacher (and subjects) to the class.
5. *Students*: add a student in the class. Note the generated Student ID.
6. Sign out. On *Register*, enter that Student ID, the student's registered email and a password. You land on Sign In with "Registration successful! You can now sign in."
7. Sign in as the teacher and record attendance, an assignment with marks, and examination results.
8. Sign in as the student to see the dashboard and record, and to report study hours.

**Notes**

- The backend does not auto-reload; restart Uvicorn after changing backend code (or add `--reload` while developing).
- Development builds show a small *Development* panel in the sidebar (API status). It is removed from production builds, which `npm run verify:bundle` checks.
- Password-reset links are written to the **backend terminal** (log-only email); nothing is sent.

---

## 15. Testing

### Backend

```powershell
cd backend
venv\Scripts\python.exe -m pytest -q
```

- **Unit tests** (`tests/unit/`): calculation rules, security helpers, configuration, logging redaction.
- **Integration tests** (`tests/integration/`): the real FastAPI app with in-memory repositories and a fixed clock. They cover authentication, registration, lockout, password flows, RBAC and scope (404 for other classes), the academic structure, records, engagement, dashboards (hand-computed fixtures) and security negatives (forged tokens, no secrets in logs).
- These tests never read `.env` and never contact Atlas.
- **Contract tests against real MongoDB** (opt-in). They create a throwaway database `eduai_test_<random>` and drop it afterwards:

```powershell
$env:EDUAI_RUN_MONGO_TESTS = "1"
venv\Scripts\python.exe -m pytest tests/test_repository_contract.py tests/test_academic_contract.py tests/test_records_contract.py
Remove-Item Env:EDUAI_RUN_MONGO_TESTS
```

### Frontend

```powershell
cd frontend
npm run lint            # oxlint
npm run test            # Vitest + Testing Library (unmocked network calls fail the test)
npm run build           # production build
npm run verify:bundle   # no development-only code in dist/
```

### End-to-end and browser checks

Each phase was verified against the real backend, frontend and Atlas, using throwaway databases that are dropped afterwards, plus headless Microsoft Edge at 1440, 1366, 768 and 390 px. The results and screenshots are in [`docs/testing/`](docs/testing/) (phase reports and `localhost_acceptance_report.md`). The orchestration scripts were run locally and are not part of the repository.

---

## 16. Security

| Control | Implementation |
|---|---|
| **Password hashing** | bcrypt, cost 12 by default (production refuses less). Passwords are never stored in clear text, logged or returned. Maximum 72 bytes (bcrypt limit), rejected rather than truncated. Policy: at least 8 characters with a letter and a digit. |
| **JWT** | HS256 only (algorithm pinned), with `iss`, `aud`, `exp`, `jti`. Lifetime 60 minutes by default. The secret must be at least 32 characters (required in production). |
| **Session invalidation** | Sign-out revokes the token's `jti` (`revoked_tokens`, TTL). Password change, reset, role change and deactivation set `tokens_valid_after`, so all older tokens stop working at once. If the revocation lookup fails, the request is refused (fail closed, 503). |
| **RBAC and data scope** | Role checks on every endpoint; teacher and student scope enforced in services (`scope.py`); out-of-scope data answers 404. Frontend guards only mirror this. |
| **Registration** | No role field (extra fields are rejected). An account is created only when the Student ID and registered email match the same active student record that has no account yet. Duplicate accounts are impossible (unique email and unique `user_id` on students). Every failure returns the same message. |
| **Account lockout** | 5 failed sign-ins lock the account for 15 minutes; the same generic message is used for wrong passwords, unknown emails and locked accounts. |
| **Rate limiting** | Per IP and per key, for example: sign-in 30 per 5 minutes per IP; registration 10 per hour per IP and 5 per hour per Student ID; forgot-password 10 per hour per IP and 3 per hour per email; reset 20 per hour per IP. In-memory, per process. |
| **One-time tokens** | Password-reset tokens are random, stored only as SHA-256 hashes, single use, 30 minutes. |
| **Temporary passwords** | Staff accounts start with a one-time temporary password (expires after 7 days) that must be changed before anything else. |
| **Audit log** | Sign-in failures, registrations, account and structure changes, record writes and settings changes are written to `audit_logs` with actor, entity and IP. No passwords or tokens. |
| **HTTP** | CORS limited to the configured origins; `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options: DENY` and `Cache-Control: no-store` on every response; API docs disabled in production. |
| **Secrets** | Only in `backend/.env` (git-ignored). `.env.example` files contain placeholders. Logs redact tokens and passwords. |
| **Input validation** | Pydantic models reject unknown fields; MongoDB validators reject malformed documents; IDs are validated before use. |

**Known trade-off (registration without email verification).** A Student ID and an email address are not secrets. Someone who knows both could register before the real student. The real student would then be refused and should contact an administrator, who can deactivate that account. Rate limits per IP and per Student ID make guessing slow. This was an explicit product decision (December 2026); email verification can be reinstated once a real email provider is chosen (D-02).

---

## 17. Current Limitations

| Limitation | Detail |
|---|---|
| **Machine learning cannot run on the development machine** | Windows Smart App Control blocks a compiled scikit-learn module, so scikit-learn and SHAP cannot be imported. NumPy, SciPy, Pandas and Joblib work. ML phases (8–11) stay pending until a safe way to run them is agreed; Smart App Control is not disabled. Predictions are shown as "Pending" everywhere and no prediction or risk level is invented. |
| **Email is log-only** | No email provider is configured (decision D-02). Password-reset links are written to the backend log; nothing is delivered. Production configuration refuses the log backend. |
| **Student ID format** | Student IDs are generated as `STU-YYYY-NNNN` (D-09) and cannot be entered manually yet, so institution IDs such as `F23-0224` cannot be used until bulk import (Phase 13) or a change to D-09. |
| **Analytics page** | Performance Analytics (Phase 7) is a placeholder. |
| **Grading scale** | No GPA/CGPA or letter-grade scale is configured; average percentage marks are used (D-06). |
| **Responsive layout** | Dashboards scroll horizontally on tablet and phone widths; see [`docs/testing/localhost_acceptance_report.md`](docs/testing/localhost_acceptance_report.md) for this and other open UI issues. |
| **Rate limits** | Kept in memory per process; they reset on restart and are not shared between several server processes. |
| **Search** | The top-bar search box is not functional yet (planned in Phase 14). |
| **Deployment** | Runs locally only; deployment is Phase 16. |

---

## 18. Development Roadmap

| Phase | Title | Status |
|---|---|---|
| 1 | Project Foundation and Environment Setup | ✅ Completed |
| 2 | UI Design Analysis and Frontend Foundation | ✅ Completed |
| 3 | Authentication and Role-Based Access Control | ✅ Completed (registration simplified in December 2026) |
| 4 | Database Design and Academic Management | ✅ Completed |
| 5 | Student, Class, Subject, Attendance, Assignment and Examination Modules | ✅ Completed |
| 6 | Admin, Teacher and Student Dashboards | ✅ Completed |
| 7 | Academic Analytics and Data Visualization | Not started |
| 8 | Dataset Collection, Preprocessing and Exploratory Data Analysis *(parallel track)* | Planned (blocked on ML runtime) |
| 9 | Machine Learning Model Development and Evaluation *(parallel track)* | Planned (blocked on ML runtime) |
| 10 | ML Model Integration with FastAPI | Planned |
| 11 | Explainable AI and Prediction History | Planned |
| 12 | Early Warning and Intervention Management | Planned |
| 13 | CSV/Excel Import and Report Generation | Planned |
| 14 | Frontend–Backend Integration Hardening | Planned |
| 15 | Testing, Security and Quality Assurance | Planned |
| 16 | Deployment and Documentation | Planned |

Every phase ends at an approval gate. Each phase's objective, tasks, tests and "done when" criteria are in [`implementation_plan.md`](implementation_plan.md).

---

## 19. Contribution Guidelines

- **Branches.** `main` holds approved work. Use a short-lived branch per change (for example `feature/analytics-filters`, `fix/dashboard-overflow`) and merge it after review.
- **Commits.** One logical change per commit, with a descriptive message in the existing style: `feat(backend): ...`, `feat(frontend): ...`, `fix: ...`, `docs: ...`. Keep backend, frontend and documentation changes in separate commits where practical.
- **Before committing**, run the backend tests, `npm run lint`, `npm run test` and `npm run build`.
- **Never commit secrets.** `.env` and `.env.local` files are git-ignored; only `.env.example` files are committed. Do not commit `backend/venv/`, `frontend/node_modules/` or `frontend/dist/`.
- **Never force-push or rewrite shared history.**
- **Data safety.** Do not reset, drop or seed the real database. Automated and destructive tests use throwaway `eduai_test_*` databases. Do not fabricate academic records or statistics.
- **Source documents.** `PRD.MD` and `design-preference/` are not edited. Changes to `implementation_plan.md` need approval. Decisions are recorded in the decision register (D-xx) in the plan.
- **Scope.** Follow the phase plan; features from later phases are not added early.

---

## 20. License and Project Information

| | |
|---|---|
| Project | Edu.AI — AI-Powered Student Performance Prediction and Academic Analytics Platform |
| Type | University final year project |
| Repository | https://github.com/MuhammadTaha156/Edu.AI |
| License | **Not yet specified.** There is no LICENSE file; all rights are reserved by the author until one is added. |
