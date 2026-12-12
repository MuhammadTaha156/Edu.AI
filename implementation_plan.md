# Edu.AI — Implementation Plan

**Document type:** Planning only. No application code has been written, no packages installed, nothing deployed.  
**Date:** December 12, 2026  
**Primary requirements source:** `PRD.MD` (v1.0; the file on disk is upper-case, the plan refers to it as "the PRD")  
**Primary visual source:** `design-preference/` (Google Stitch export, read-only)  
**Status:** Revision 3. Planning is complete and approved in the areas listed below. **No application code has been written. Development starts only after your explicit go-ahead for Phase 1.** Decisions are tracked in [Section 4.4](#44-decision-register). Readiness is summarised in [Appendix A](#appendix-a-implementation-readiness-report).

**Revision 3 change log:**

| Area | Change |
|---|---|
| D-01 | Approved and confirmed: admin-created teacher accounts are automatically approved. The open interpretation question is closed. |
| D-02 | **Pending: email provider selection.** Email delivery itself is required. A log-only email backend is used until a provider is chosen. Section 4.4.7. |
| D-03, D-04 | Approved (unchanged). |
| D-15 | Remains pending until Phase 8. |
| D-16 | Approved: the JWT security improvements in Section 6.5. |
| D-17 | Approved **conditionally**: Python 3.14, subject to the Phase 1 environment verification. |
| D-18 (new) | Approved: the 16-collection database architecture, subject to the conditions in Section 9.0. |
| Section 4.6 (new) | Phase 1 blockers: none are decisions. Two user actions and one approval are needed. |
| Appendix A (new) | Implementation readiness report. |
| Phases and diagrams | All 16 phases and all 5 Mermaid diagrams are unchanged in structure. Phase 1 and Phase 3 text was adjusted for the D-02 and D-17 outcomes. |

**Revision 2 change log (December 12, 2026):**

| Area | Change |
|---|---|
| D-01 | Approved: student-only self-registration verified against Student ID **and** registered email, plus email verification; admin-created teacher accounts; no public admin registration. Section 4.4.2. |
| D-03 | Approved: students report weekly study hours, teachers record participation; period and source recorded. Section 4.4.3. |
| D-04 | Approved: 50 / 70 performance thresholds. **Performance category and risk severity are now separate**, with a documented risk scoring policy. Section 4.2. |
| D-15 | Remains **pending until Phase 8**, with a verification checklist. Synthetic data option removed. Section 4.4.5. |
| D-17 (new) | Python version: compatibility checked on this machine. Recommendation: Python 3.14. Section 4.4.6. |
| Collections | Reduced from 21 to **16**. Each remaining collection is justified in Section 9.0. |
| JWT | Logout and revocation reviewed; seven weaknesses fixed in Section 6.5. |
| Dependent sections | 3 (actions only), 4, 5, 6.5, 7.2, 7.3, 7.5, 8, 9, 10, 11, 12 (Phases 1, 3, 4, 5, 6, 8, 10, 12, 13), 13, 14, 15, 16, 17, 19. All 16 phases and all 5 Mermaid diagrams are kept.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Reference Document Analysis](#2-reference-document-analysis)
3. [PRD and Design Consistency Audit](#3-prd-and-design-consistency-audit)
4. [Identified Gaps and Recommendations](#4-identified-gaps-and-recommendations)
5. [Confirmed Technology Stack](#5-confirmed-technology-stack)
6. [System Architecture](#6-system-architecture)
7. [Mermaid Diagrams](#7-mermaid-diagrams)
8. [Recommended Project Folder Structure](#8-recommended-project-folder-structure)
9. [Database Architecture](#9-database-architecture)
10. [API Implementation Plan](#10-api-implementation-plan)
11. [Module-Wise Development Phases](#11-module-wise-development-phases)
12. [Detailed Tasks for Each Phase](#12-detailed-tasks-for-each-phase)
13. [Machine Learning Implementation Strategy](#13-machine-learning-implementation-strategy)
14. [Testing and Quality Assurance](#14-testing-and-quality-assurance)
15. [Deployment Strategy](#15-deployment-strategy)
16. [Development Dependencies](#16-development-dependencies)
17. [Risk Assessment and Mitigation](#17-risk-assessment-and-mitigation)
18. [Definition of Done](#18-definition-of-done)
19. [Final Implementation Checklist](#19-final-implementation-checklist)

Appendix: [A. Implementation Readiness Report](#appendix-a-implementation-readiness-report)

---

# 1. Project Overview

**Edu.AI** is a web application for managing academic records (students, classes, attendance, assignments, examinations) and predicting student performance with supervised machine learning. It serves three roles: Administrator, Teacher and Student. Its distinguishing feature is the ML layer: expected marks (regression), a performance category (At Risk / Average / Good), a risk level, a confidence value, and a per-prediction explanation of which inputs pushed the result up or down.

**Scale assumption (FYP):** one institution, a few thousand students at most, one backend service, one database, one set of trained model files. No microservices.

**Delivery approach:** vertical slices. Each phase delivers backend, database and frontend for one module together, so every phase ends with something demonstrable. The ML work (Phases 8–9) runs as a parallel track because dataset availability is the largest schedule risk and its output (the feature contract) shapes the prediction form and API.

**Current workspace state (inspected):**

| Item | State |
|---|---|
| `PRD.MD` | Present (upper-case name). Untracked in Git. |
| `design-preference/` | Present. 12 screen folders + `precision_academic/DESIGN.md`. 25 files. |
| `frontend/` | Stock Vite + React template (`App.jsx`, `App.css`, `hero.png`, `react.svg`). Installed: React 19, React Router 7, Axios, Recharts 3, Lucide React. **Tailwind is not installed.** |
| `backend/` | Contains only `venv/`. No application code. |
| `ml/`, `docs/` | Empty folders. |
| Root `.gitignore` | Missing. |
| `backend/venv` | Python 3.15.2. Holds `motor`, `passlib`, `python-jose`. `pandas` and `scikit-learn` **fail to import** here because Windows Smart App Control blocks their compiled files (Section 4.4.6). `pyvenv.cfg` also points to a different path (`E:\Vibe Coding\Edu.AI\venv`). Recreate in Phase 1. |

---

# 2. Reference Document Analysis

## 2.1 PRD summary (all sections read)

| PRD section | Extracted content |
|---|---|
| §1–3 Vision, goals, objectives | Central academic record platform; predict results; flag at-risk students; explainable insights; dashboards; CSV/Excel import; reports. |
| §4 Roles | **Admin:** users, teachers, students, classes, subjects, departments, semesters, institution analytics, reports, system config, activity monitoring. **Teacher:** assigned classes/students, attendance, assignment marks, exam results, predictions, at-risk view, interventions, reports. **Student:** read-only own profile, attendance, assignments, results, progress, predictions, risk, teacher recommendations/interventions. |
| §5 FR-01…FR-15 | Auth/RBAC, role dashboards, student management, academic records, attendance, assignments, ML prediction, model comparison, explainability, early warning, bulk import, analytics, reports/export, prediction history, interventions. |
| §6 NFR-01…06 | Security, performance (pagination, indexes, non-blocking inference), scalability (modular, ML train/infer separated), usability, reliability, maintainability. |
| §7 Stack | React, Vite, Tailwind, React Router, Axios, Recharts, Lucide, FastAPI, MongoDB Atlas, PyMongo Async, JWT, Argon2 or bcrypt, scikit-learn, Pandas, NumPy, SHAP, Joblib, Pytest, HTTPX. |
| §8–9 Architecture, DB | Three layers; 8 collections: users, students, classes, academic_records, attendance, assignments, predictions, interventions. |
| §10 API | `/api/v1` endpoints for auth, users, students, attendance, academic-records, predictions, analytics, import, reports. |
| §11 ML | Six input features; regression + classification; four algorithms each; MAE/MSE/RMSE/R²; accuracy/precision/recall/F1/confusion matrix; preprocessing; pipeline reuse at inference; limitations must be displayed. |
| §12 UI | Light theme, indigo/blue, responsive; 4 public, 8 admin, 11 teacher, 7 student, 4 shared pages. |
| §13 Workflows | Student management, prediction, early warning. |
| §14–15 | Unit/integration/ML/security/UAT testing; independent deploy of frontend and backend; HTTPS, CORS, logging, backups, monitoring. |
| §16 Scope | In-scope list; out of scope: LMS, video, invigilation, fees, payroll, parent app, native apps, handwriting grading, **ERP integration**. |
| §17 Acceptance | 16 criteria (all carried into [Section 18](#18-definition-of-done)). |

## 2.2 Design export inventory (all files inspected)

The export contains **only HTML and PNG files plus one `DESIGN.md`**. There are no standalone CSS, JavaScript, React, font or image-asset files. Each `code.html` is self-contained: it loads Tailwind from the CDN (`cdn.tailwindcss.com`, with a `tailwind.config` block), Inter and Material Symbols from Google Fonts, and has small inline scripts (sidebar collapse, tab switching, attendance toggle, tooltips, a toast). All links are `href="#"`, so **the export defines no routing**. Charts are hand-built from CSS bars and inline SVG, not a chart library.

| # | Folder | Screen | Role it serves | Interactions found in the HTML |
|---|---|---|---|---|
| 1 | `edu.ai_login_registration` | Sign in / Register (tabbed) | Public | Tab switch; fields: email, password, remember me; register: full name, email, password, confirm, role (Student/Teacher); note "Administrator accounts are provisioned by institution IT". |
| 2 | `edu.ai_administrator_dashboard` | Administrator Dashboard | Admin | 6 KPI cards, performance distribution bars, semester trend line, attendance breakdown, department-wise bars, recent activities, at-risk preview table, user menu (Profile Settings, Institution Preferences, Sign Out). |
| 3 | `edu.ai_teacher_dashboard` | Teacher Dashboard | Teacher | 5 KPI cards, class performance trend, subject-wise bars, attendance trend, "Students Requiring Attention" table, recent activities. |
| 4 | `edu.ai_student_dashboard` | Student Dashboard | Student | 4 KPI cards (attendance, assignments, exam average, predicted performance), progress chart, recent results table, teacher recommendations. Reduced sidebar. |
| 5 | `edu.ai_student_directory` | Student Directory | Admin, Teacher | Search, department/class/semester filters, Add Student, table (ID, name, email, department, class, semester, avg marks, attendance, status, View Profile, Edit), pagination. |
| 6 | `edu.ai_student_profile` | Student Profile | Admin, Teacher (and Student, own) | Header with risk badge; Export Report, Log Intervention; tabs Overview/Attendance/Assignments/Examinations/ML Prediction/Interventions; KPI cards; trend chart; ML summary; risk indicators; intervention history. Only the Overview tab content is designed. |
| 7 | `edu.ai_attendance_management` | Attendance Management | Teacher | Class/subject/date selectors, Mark All Present, per-student Present/Absent/Leave toggle, live Today's % card, low-attendance alert (<75%), monthly trend, Save Attendance, toast. |
| 8 | `edu.ai_assignments_examinations` | Assignments & Examinations | Teacher | Tab switch (Assignments/Examinations), search, Create button, table (title, subject, class, max marks, deadline/date, avg score, status), class-wise bar chart, grade distribution, quick marks entry (letter grades). |
| 9 | `edu.ai_academic_analytics` | Performance Analytics | Admin, Teacher | Filters (term, department, class), Export Report, 5 charts: distribution, subject-wise, attendance vs performance scatter, assignment vs exam, semester trends; tooltips; export toast. |
| 10 | `edu.ai_ml_performance_prediction_explainable_ai` | ML Performance Prediction | Teacher (Admin) | Student + semester selectors; attendance slider and 5 numeric inputs; Generate Prediction; result ring (expected marks), category, risk level, confidence; SHAP-style contribution bars; "not causal" disclaimer; "Sample / Demo Data" banner. |
| 11 | `edu.ai_at_risk_students_dashboard` | At-Risk Students | Teacher, Admin | 4 KPI cards, tabs (All/High/Medium/Low), search + department filter, table with main risk factors and last prediction date, Export CSV, Run Prediction, pagination. |
| 12 | `edu.ai_bulk_import_reports_settings` | Data Import, Reports & Settings hub | Admin | Target toggle (Student Profiles/Academic Records), drag-and-drop upload (.csv/.xlsx, 25 MB), preview with column mapping and validation status, import summary, Confirm Import, Quick Reports (PDF/CSV), settings toggles, active role. |
| — | `precision_academic/DESIGN.md` | Design system | — | Color tokens, Inter type scale, 12-column grid, 240/64 px sidebar, radii, elevation, component rules. |

**Shared layout:** every staff screen uses the same left sidebar (Dashboard, Students, Classes, Attendance, Assignments, Examinations, Performance Analytics, ML Predictions, At-Risk Students, Reports, Settings), a top bar with search, notifications, help and a user menu, and breadcrumbs. The student dashboard uses a reduced sidebar (Dashboard, Attendance, Assignments, Examinations, Performance Analytics, Settings).

**Observation on screenshots:** the administrator dashboard screenshot renders without a sidebar and in a fallback serif font (the font did not load in the export render). The HTML itself contains the sidebar and Inter. This is an export artefact, not a design intent. `DESIGN.md` governs.

## 2.3 Design-system facts that affect implementation

| Topic | Fact | Consequence |
|---|---|---|
| Tokens | Tailwind config in each HTML uses Material-style names (`primary`, `primary-container`, `surface-container-*`, `on-surface-variant`, `outline-variant`, …) with values from `DESIGN.md` front matter (e.g. `primary #3525cd`, `primary-container #4f46e5`, `surface #faf8ff`). | Port this token set once into the Tailwind theme and reuse the same class names. |
| Prose vs tokens | `DESIGN.md` prose says canvas `#F8FAFC`, text `#0F172A`, border `#E2E8F0`; the front-matter tokens say `#faf8ff`, `#131b2e`, `#c7c4d8`. | **[D-12]** Use the front-matter tokens (these are what the screens actually render with). |
| Icons | HTML uses Material Symbols; `DESIGN.md` and the approved stack say Lucide-style icons. | Map each Material icon name to a Lucide equivalent (table in Phase 2). |
| Charts | Hand-drawn CSS/SVG. | Rebuild with Recharts. Match colours and layout, not markup. |
| Fonts | Inter 400/500/600/700 from Google Fonts. | Self-host or install via a package so the app works offline and without third-party requests. |
| Numbers | `tabular-nums` on all metrics. | Global utility class. |
| Layout | Sidebar 240 px / 64 px collapsed; breakpoints 1024 / 768; mobile sidebar toggles. | Implement one `AppShell`. |

---

# 3. PRD and Design Consistency Audit

**Method:** every PRD functional requirement, role page list (§12.2) and workflow was compared with the 12 inspected screens. Design-only elements were compared back against the PRD.

**Overall verdict: partially consistent.** The designs cover the core teaching and ML flows well (login, three dashboards, directory, profile, attendance, assignments/exams, analytics, prediction, at-risk, import). They omit most administration screens, all auth recovery screens, intervention management, prediction history, model metrics and report selection. They also introduce several fields and features the PRD does not define, and use label sets that differ from the PRD.

**Status legend:** Matched · Partially Matched · Missing in Design · Missing in PRD · Inconsistent

| ID | PRD Requirement | Design Reference | Status | Required Action |
|---|---|---|---|---|
| A-01 | FR-01 Login / logout | Login screen "Sign In" tab; "Sign Out" in admin user menu | Matched | Build as designed. |
| A-02 | FR-01 Registration (admin registers/manages users, §4.1) | Register tab with Student/Teacher role choice; "Administrator accounts are provisioned by institution IT" | Inconsistent | Resolved by approved **D-01** (4.4.2). The design changes: Teacher option removed from the Register tab; fields become Student ID, registered email, password, confirm; no role choice. |
| A-03 | FR-01 Password reset | "Forgot password?" link only; no forgot or reset screen | Missing in Design | Design Forgot Password and Reset Password pages from existing tokens (Phase 2). |
| A-04 | FR-01 Profile management / Change Password (§12.2 shared) | "Profile Settings" menu item; no screen | Missing in Design | Design Profile Settings and Change Password pages (Phase 3). |
| A-05 | §12.2 Landing page | None (login page has a marketing panel) | Missing in Design | **[D-11]** Reuse the login hero panel as the public entry; landing page is P2. |
| A-06 | FR-01 Token expiry handling / 403 / 404 | None | Missing in Design | Add Not Found, Forbidden and Session-expired states using existing components. |
| B-01 | FR-02 Admin dashboard (students, teachers, classes, performance, attendance, at risk, charts) | `edu.ai_administrator_dashboard` | Matched | Build as designed. Extras listed under C-section. |
| B-02 | FR-02 Teacher dashboard | `edu.ai_teacher_dashboard` | Matched | Build as designed. |
| B-03 | FR-02 Student dashboard incl. **subject-wise performance** | `edu.ai_student_dashboard` (no subject-wise chart) | Partially Matched | Add a subject-wise Recharts bar using existing card style; flag as design addition. |
| C-01 | FR-03 Student list, search, filters (class, semester, department, **status**) | `edu.ai_student_directory` (no status filter, no Deactivate) | Partially Matched | Add status filter and Deactivate action using existing patterns. |
| C-02 | FR-03 Add / edit student | Buttons exist; form not designed | Missing in Design | Design Add/Edit Student modal in Phase 5. |
| C-03 | FR-03 Student profile, academic history, individual report | `edu.ai_student_profile` (only Overview tab designed) | Partially Matched | Build Overview from design; build other tabs reusing table/chart components. |
| C-04 | FR-03 Student fields (contact information, program, enrollment) | Profile shows department, program, class, semester, enrollment date; no contact fields | Partially Matched | Add contact fields to the form and profile. |
| C-05 | FR-03 Student ID | Five different ID formats across screens (`STU-2025-0418`, `22CS0418`, `CS-2101`, `#20481`, `STU-1042`) | Inconsistent | **[D-09]** One format `STU-YYYY-NNNN`. |
| AC-01 | FR-04 Exam results entry (quiz, midterm, final) | Examinations tab lists exam events; no per-student result entry | Partially Matched | Design a result-entry table (reuse quick-marks pattern). |
| AC-02 | FR-04 Marks are numeric (`marks_obtained`/`total_marks`) | Quick marks entry uses letter grades (A, B+, D) | Inconsistent | Enter numeric marks; show derived grade as a read-only badge. |
| AC-03 | FR-04 Exam scheduling (not in PRD collections) | Examinations tab has "Scheduled" status, future dates | Missing in PRD | No `examinations` collection (see 9.0). Scheduling and the "Scheduled/Upcoming" statuses are not supported in v1; this is a documented design deviation. The Examinations tab lists exam sessions derived from `academic_records`. |
| AC-04 | FR-05 Record attendance (Present/Absent/Leave) | `edu.ai_attendance_management` | Matched | Build as designed. |
| AC-05 | FR-05 Attendance history / summaries | Per-student cumulative % and 30-day trend; no history-by-date view | Partially Matched | Add a history view in the Attendance tab of the student profile. |
| AC-06 | FR-05 Statuses Present / Absent / Leave only | Admin dashboard shows Late Arrivals, Excused, Unexcused categories | Inconsistent | **[D-05]** Admin chart shows Present / Absent / Leave. |
| AC-07 | FR-05 Attendance by subject | Design selects Class + Subject + Date; PRD `attendance` has no `subject_id` | Inconsistent | Add `subject_id` to attendance (Section 9). |
| AC-08 | FR-06 Create assignment, max marks, deadline, record scores | Table, status chips, quick marks entry; "Create Assignment" form not designed | Partially Matched | Design the Create/Edit Assignment modal. |
| AC-09 | FR-06 Assignment scores storage | PRD `assignments` has no score fields | Missing in PRD | Embed a `scores[]` array in `assignments` (PRD §9.6 already says the collection stores student scores). No new collection. |
| AC-10 | Submission timing ("14/15 On Time", "avg submission 1.4 days early") | Student dashboard, student profile | Missing in PRD | Store `submitted_at` inside each embedded score; compute on-time counts from it. Otherwise remove the metric. |
| E-01 | FR-07 Six input features | Prediction screen has the same six inputs | Matched | Build as designed. |
| E-02 | FR-07 Outputs (marks, category, risk level, confidence) | Result ring, category, risk chip, confidence | Matched | Build as designed. |
| E-03 | FR-07 Category labels At Risk / Average / Good | Prediction: "Good"; directory: Good/Average/At-Risk; at-risk page: High/Medium/Low Risk; teacher dashboard: Critical/At Risk | Inconsistent | Resolved by approved **D-04** (4.2): performance **category** (At Risk / Average / Good, from marks) and **risk level** (High / Medium / Low, from a scoring policy) are two separate fields. "Critical" is renamed High. |
| E-04 | FR-07 Study hours and class participation inputs | Present in the form; **no module records them** | Missing in PRD | Resolved by approved **D-03** (4.4.3): students report weekly study hours, teachers record participation, with period and source stored. Screens for both must be designed (not in the export). |
| E-05 | FR-07 "No future marks as input" | Form includes "Previous Exam Marks" only | Matched | Enforce in feature contract. |
| E-06 | FR-07 Teacher reviews/confirms input data (§13.2) | Inputs are editable; no auto-fill from records shown | Partially Matched | Pre-fill from database on student select; keep editable. Needs `GET /predictions/features/{id}`. |
| E-07 | FR-08 Model comparison and metrics (MAE, MSE, RMSE, R², confusion matrix) | Only a "Random Forest v2.4" badge | Missing in Design | Design a Model Performance panel (Admin/Teacher). Phase 11. |
| E-08 | FR-08 Metric set includes MSE | — | Matched | Include MSE in comparison tables as PRD requires (RMSE is the headline metric). |
| E-09 | Model version | Admin footer "Model v4.2 Active"; other screens "v2.4" | Inconsistent | Version comes only from the model artifact metadata (`metadata.json`) and is stored on every prediction. |
| E-10 | FR-09 Explainability + "not causal" statement | "Why this prediction?" panel + disclaimer | Matched | Build as designed. |
| E-11 | FR-14 Prediction history, compare over time | "ML Prediction" tab exists in profile; not designed | Missing in Design | Design history list + change-over-time chart (Phase 11). |
| E-12 | §11.5 Show model limitations | Only the "not causal" line and a "Sample/Demo Data" banner | Partially Matched | Add a persistent limitations note on prediction screens. |
| E-13 | Prediction "dropout" probability (admin preview subtitle: "predictive dropout & grade-drop probability") | Admin dashboard | Missing in PRD | No dropout model exists. Reword the subtitle (e.g. "Prioritized by predicted risk"). |
| E-14 | Batch "Run Prediction" for a cohort | At-risk page button | Missing in PRD | Add batch prediction endpoint (needed to populate the early warning list). |
| F-01 | FR-10 At-risk identification, indicators, risk filter, export | `edu.ai_at_risk_students_dashboard` | Matched | Build as designed. |
| F-02 | FR-10 Highlight declining performance | KPI "Students with Declining Performance (19)" | Partially Matched | Needs a definition **[D-08]**. Design shows the count only. |
| F-03 | FR-10 "Main Risk Factors" per student | Free-text chips such as "Low Attendance, Declining Quiz Scores" | Partially Matched | Generate from SHAP/contribution output (top negative drivers) plus rule flags. |
| F-04 | FR-15 Create intervention (notes, action, follow-up date, status) | "Log Intervention" button; history list on profile; no form | Missing in Design | Design intervention form, status chips, follow-up view. |
| F-05 | §12.2 Teacher "Interventions" page | None | Missing in Design | Design Interventions list page (Phase 12). |
| F-06 | FR-15 Track subsequent performance | None | Missing in Design | Show before/after score trend inside the intervention detail. |
| G-01 | FR-12 Analytics charts (distribution, subject, semester, attendance, assignment, exam, at-risk distribution, progress over time) | `edu.ai_academic_analytics` (5 charts + semester trend with at-risk rate) | Partially Matched | Add at-risk distribution and exam-performance views. |
| G-02 | Analytics filters and export | Term, department, class filters; Export Report | Missing in PRD | Accept as design addition (low risk). |
| G-03 | FR-12 "Charts generated using Recharts" | Hand-built CSS/SVG | Inconsistent | Rebuild all charts in Recharts. |
| H-01 | FR-11 Upload, validate, preview, errors, confirm, summary | Bulk import tab | Matched | Build as designed. |
| H-02 | FR-11 Duplicate detection | Not shown | Partially Matched | Add "Duplicates" row to summary and an error log download. |
| H-03 | FR-11 Academic records import | Toggle exists; only student columns shown in preview | Partially Matched | Define academic record import columns (Phase 13). |
| H-04 | FR-13 Six report types, PDF and CSV | Quick Reports: two buttons (PDF, CSV) | Partially Matched | Design a report selection screen (type, class/student, format). |
| I-01 | §12.2 Admin: User Management | None | Missing in Design | Design (table + create/edit modal). |
| I-02 | §12.2 Admin: Teacher Management | None | Missing in Design | Design (filter of users by role + teacher assignments). |
| I-03 | §12.2 Admin/Teacher: Class Management / My Classes | Nav item "Classes" exists; no screen | Missing in Design | Design Class list/detail (Phase 5). |
| I-04 | §4.1 Manage subjects, departments, semesters | None | Missing in Design | Design simple CRUD pages (Phase 4/5). |
| I-05 | §4.1 System configuration | Settings tab has two toggles and a role label | Partially Matched | Add configurable thresholds (attendance, risk) to Settings. |
| I-06 | §4.1 Monitor platform activities | "Recent Activities" feed on admin dashboard | Partially Matched | Back with `audit_logs`; add full Activity Log page (P2). |
| I-07 | §12.2 Notifications page | Bell icon with unread dot | Missing in Design | Design a Notifications list (P2). PRD has no notification collection: see Section 9. |
| J-01 | §12.2 Student pages: My Profile, My Attendance, My Assignments, My Exam Results, My Predictions, Academic History | Student sidebar has Attendance/Assignments/Examinations/Performance Analytics; no student-specific screens; no ML entry | Missing in Design | Reuse staff screens in read-only, self-scoped mode; design My Predictions and Academic History. |
| J-02 | §4.3 Student sees teacher recommendations/interventions | Student dashboard "Teacher Recommendations" | Matched | Source from `interventions` where visible to student. |
| K-01 | Design: CGPA, class rank, "Top 12%" | Student profile | Missing in PRD | **[D-06]** Not computable without a credit/grade scale. Replace with average percentage, or defer. |
| K-02 | Design: "LMS Engagement 4.6 hrs/week" risk indicator | Student profile | Missing in PRD | LMS is out of scope (§16). Remove. |
| K-03 | Design: "Auto-Sync SIS" toggle | Settings tab | Missing in PRD | ERP/SIS integration is out of scope (§16). Remove. |
| K-04 | Design: "At-Risk Alert Emails" toggle | Settings tab | Missing in PRD | **[D-07]** Defer. In-app notifications only for v1. |
| K-05 | Design: "SOC2 Type II & FERPA Compliant" badge | Login screen | Missing in PRD | Unverifiable compliance claim. Remove. |
| K-06 | Design: Global search (students, classes, IDs, models) | Top bar on all screens | Missing in PRD | Implement as student/class search only (P2). |
| K-07 | Design: department-wise chart, student:teacher ratio | Admin dashboard | Missing in PRD | Keep; both derive from existing data. |
| K-08 | Design: "Institutional Plan v2.4" label | Settings hub | Missing in PRD | Remove. |
| L-01 | §12.2 Role-specific navigation | One shared sidebar for admin/teacher; reduced one for student | Inconsistent | **[D-10]** Single `AppShell`, nav items filtered by role (matrix in Section 8.3). |
| L-02 | Module names | "Performance Analytics" (nav) vs "Academic Analytics" (header/title) vs PRD "Academic Analytics"; "Examinations" vs PRD "Examination Records"; "Students" vs "Student Directory/Management" | Inconsistent | **[D-13]** Use the single name **Performance Analytics** for both the nav item and the page title. |
| L-03 | Dashboard metrics | At-risk = 94 is "3.8% of enrollment" on admin and "7.6% of cohort" on the at-risk page | Inconsistent | Demo values. All percentages are computed by the API from one definition. |
| L-04 | Terms | "Fall 2024–25", "Fall 2026", "Fall 2025", "Sem 6", "Spring Term 2025" mixed | Inconsistent | **[D-14]** `academic_year` + `term` + program `semester` number, defined once. |
| L-05 | NFR-04 Responsive, light theme, indigo accent | `DESIGN.md` + HTML breakpoints | Matched | Implement as specified. Run a contrast check (not verified in this audit). |
| L-06 | §7 Tailwind / Lucide | HTML uses Tailwind CDN and Material Symbols | Inconsistent | Install Tailwind via Vite; replace Material Symbols with Lucide. |
| L-07 | "Sample / Demo Data" banners (prediction, student dashboard, profile) | Present | Missing in PRD | Show only when `DEMO_MODE=true`. |

Counts per status are in [Section 4.1](#41-audit-statistics).

---

# 4. Identified Gaps and Recommendations

## 4.1 Audit statistics

The audit table in Section 3 contains **75 line items**.

| Status | Count |
|---|---|
| Matched | 13 |
| Partially Matched | 17 |
| Missing in Design | 16 |
| Missing in PRD | 16 |
| Inconsistent | 13 |

Row IDs: letter groups A (auth), B (dashboards), C (students), AC (academic records, attendance, assignments), E (ML), F (early warning), G (analytics), H (import/reports), I (administration), J (student pages), K (design-only items), L (cross-cutting).

## 4.2 Canonical definitions

### 4.2.1 Performance classification (approved, D-04)

The category describes **academic outcome in marks**. It is not a risk rating.

| Category | Marks (0–100) | Boundary rule |
|---|---|---|
| At Risk | below 50 | 49.99 and lower |
| Average | 50 to 69 | 50 ≤ marks < 70 |
| Good | 70 to 100 | marks ≥ 70 |

- Stored in `system_settings.category_thresholds` as `{at_risk_below: 50, good_from: 70}`. Admin can change them (validated: `0 < at_risk_below < good_from ≤ 100`).
- **Two uses:** (1) *observed* band computed from a student's actual average marks (directory "Performance Status", analytics); (2) *predicted* category returned by the classifier.
- The classifier is trained on labels made with the thresholds in force at training time, recorded in the artifact's `metadata.json`. If an Admin changes the thresholds, observed bands change immediately, the classifier does **not** change until it is retrained, and the Settings page and prediction responses show a warning (`category_thresholds_used` vs current settings).

### 4.2.2 Risk severity and scoring policy (approved, D-04)

Risk is a separate result: **High, Medium or Low**, derived from a 0–100 risk score. A student predicted "Good" can still be Medium risk (for example poor attendance and a declining trend). A student predicted "At Risk" can be Medium or High.

**Score = sum of four components (maximum 100):**

| Component | Max points | Default rule |
|---|---|---|
| Model outlook | 50 | `50 × P(At Risk)` from the classifier's class probability |
| Attendance | 20 | 0 if attendance ≥ attendance threshold (75 %). Otherwise `min(20, 20 × (threshold − attendance) / 15)` |
| Performance trend | 15 | 15 if the decline is ≥ `declining_drop_points` (10 marks points). 7 if the decline is at least half of that. Otherwise 0 |
| Assignment completion | 15 | `15 × (missing + 0.5 × late) / assignments due in the term`, capped at 15 |

**Levels (defaults):** High ≥ 60 · Medium ≥ 30 and < 60 · Low < 30.  
**Floor rule:** if the predicted category is At Risk, the level is at least Medium.  
**Missing data:** a component that cannot be computed (for example no assignments due yet) scores 0 and is listed in `not_evaluated`. The total is not rescaled.

**Stored per prediction:** `risk_score`, `risk_level`, `risk_breakdown` (points per component plus the inputs used), `risk_policy_version`. Old predictions keep the policy version they were created under.

**Configurable (Admin → Settings, in `system_settings.risk_policy`):** component maximums (must sum to 100), attendance threshold and gap, `declining_drop_points`, `medium_from`, `high_from` (`0 < medium_from < high_from ≤ 100`). Every change increments `risk_policy_version` and is written to `audit_logs`. Changes affect new predictions only.

**Worked examples (arithmetic from the rules above, not model output):**

| Predicted category | P(At Risk) | Attendance | Trend | Assignments | Score | Level |
|---|---|---|---|---|---|---|
| Good | 0.05 | 55 % | declining ≥ 10 | none missing | 2.5 + 20 + 15 + 0 = 37.5 | **Medium** |
| At Risk | 0.70 | 90 % | stable | none missing | 35 + 0 + 0 + 0 = 35 | **Medium** |
| At Risk | 0.90 | 60 % | declining ≥ 10 | 1/3 missing | 45 + 20 + 15 + 5 = 85 | **High** |
| Good | 0.02 | 92 % | stable | none missing | 1 | **Low** |

**Honest limits:** these weights and cut-offs are an initial rule set. They are not validated against real outcomes. The UI calls the result a screening aid, and Phase 12 reviews the score distribution on real or seeded data and adjusts the defaults with your approval.

**Colours and labels:** High = danger red, Medium = warning amber, Low = success green. The design's "Critical" is renamed High. The At-Risk page lists High and Medium by default; the Low tab shows Low-risk students.

### 4.2.3 Other definitions

| Item | Definition |
|---|---|
| Attendance % | `Present / (Present + Absent + Leave) × 100` per PRD FR-05. Leave counts as a held class and not attended **[D-05, proposed]**. |
| Low-attendance threshold | 75 % (design), in `system_settings.attendance.threshold`. Target 90 %. |
| Declining performance | Latest assessment-window average is at least `declining_drop_points` (10) below the previous window **[D-08, proposed]**. |
| Student business ID | `STU-YYYY-NNNN`, field `student_code` **[D-09, proposed]**. |
| Average marks | Mean of `marks_obtained / total_marks × 100` over the selected term's academic records. |
| Directory "Performance Status" | Observed category of the student's current average marks. |

## 4.3 PRD gaps (things the PRD needs but does not define)

| ID | Gap | Resolution |
|---|---|---|
| P-01 | No `subjects`, `departments`, `academic_terms` although admin manages them (§4.1) | Add the three collections (justified in 9.0). |
| P-02 | No place to store assignment scores or submission time | Embed `scores[]` in `assignments`. No new collection. |
| P-03 | No exam header (title, date) | No new collection. `academic_records` carries `exam_title`, `exam_date`, `exam_group_id`. |
| P-04 | No audit, settings, notification or token-revocation storage | Add `audit_logs`, `system_settings`, `notifications`, `revoked_tokens`. Password-reset and email-verification tokens are embedded in `users`. |
| P-05 | `GET /predictions/model-metrics` has no storage | Served from `metrics.json` and `metadata.json` in the model artifact folder. No collection. |
| P-06 | Import preview → confirm needs state | Stateless: the same endpoint with `mode=preview` or `mode=commit`. No collection. |
| P-07 | `students.student_id` (business ID) collides with `student_id` (ObjectId reference) elsewhere | Rename the business field to `student_code`. |
| P-08 | API list lacks classes, subjects, departments, terms, assignments, exam sessions, engagement, interventions, notifications, settings, batch prediction, feature pre-fill, more report types, change-password, email verification, user creation | Added in [Section 10](#10-api-implementation-plan), each marked "Added". |
| P-09 | `attendance` has no `subject_id` | Add. |
| P-10 | Study hours and participation have no source | **Resolved by D-03.** |
| P-11 | How a student user links to a student record created earlier (§13.1) | **Resolved by D-01.** |
| P-12 | Token lifetime and logout semantics not specified | Section 6.5. |
| P-13 | "Risk level" is used but never defined | **Resolved by D-04** (4.2.2). |
| P-14 | No screens for reporting study hours or recording participation | Design from existing components in Phase 5 (design addition). |

## 4.4 Decision register

### 4.4.1 Status table

| ID | Decision | Status | Resolution | Needed by |
|---|---|---|---|---|
| D-01 | Account registration and approval | **Approved** | Section 4.4.2. Admin-created teacher accounts are automatically approved. Students register with an existing Student ID and registered email, then verify by email. | Phase 3 |
| D-02 | Email delivery service | **Pending: provider selection** | Email delivery is required (student verification, password reset, teacher setup link). The provider is not chosen. Development uses a log-only backend. Section 4.4.7. | Before Phase 3 end-to-end testing |
| D-03 | Study hours and class participation | **Approved** | Section 4.4.3. Weekly student-reported study hours; monthly teacher-recorded participation. | Phase 5 |
| D-04 | Performance classification and risk severity | **Approved** | Section 4.2. Thresholds 50 and 70; risk severity separate. | Phase 4 |
| D-05 | Leave in attendance % | Proposed default | Counts as held, not attended. | Phase 5 |
| D-06 | CGPA and rank | Proposed default | Drop both (no credit or grading rules in the PRD). | Phase 5 |
| D-07 | Email alerts for risk | Proposed default | Defer. In-app notifications only. | Phase 12 |
| D-08 | Declining-performance rule | Proposed default | Drop of at least 10 marks points between consecutive windows. Value configurable. | Phase 12 |
| D-09 | Student ID format | Proposed default | `STU-YYYY-NNNN`. | Phase 5 |
| D-10 | Navigation per role | Proposed default | Matrix in Section 8.3. | Phase 2 |
| D-11 | Landing page | Proposed default | Not built in v1. | Phase 2 |
| D-12 | Design token source | Proposed default | `DESIGN.md` front-matter tokens. | Phase 2 |
| D-13 | Analytics page name | Proposed default | "Performance Analytics". | Phase 2 |
| D-14 | Academic period model | Proposed default | `academic_year` + `term`, plus program `semester` number. | Phase 4 |
| D-15 | Dataset selection | **Pending until Phase 8** | Section 4.4.5. No dataset is selected or assumed. | Phase 8 (Gate G-ML) |
| D-16 | Token strategy and JWT security | **Approved** | The improvements in Section 6.5 (revocation, `tokens_valid_after`, fail-closed, role from database, pinned algorithm, `iss`/`aud`, `sessionStorage` default). | Phase 3 |
| D-17 | Python version | **Approved conditionally** | Python 3.14, subject to the Phase 1 environment verification passing. Section 4.4.6. | Phase 1 |
| D-18 | Database architecture | **Approved** | The 16-collection design in Section 9, subject to the conditions in Section 9.0. | Phase 4 |

"Proposed default" means the plan uses that value but you have not confirmed it. None of the Proposed defaults blocks Phase 1 (Section 4.6). Confirm the Phase 2 items (D-10 to D-13) before Phase 2 starts, D-14 before Phase 4, D-05, D-06 and D-09 before Phase 5, and D-07 and D-08 before Phase 12.

### 4.4.2 D-01 Account registration and approval (approved)

| Role | Rule |
|---|---|
| Administrator | **No public registration.** The registration endpoint can never create an admin and does not accept a `role` field. The first admin is created by `scripts/create_admin.py` (credentials from a prompt or environment). Further admins are created by an existing admin through `POST /users`, and the action is audited. |
| Teacher | **No public registration.** An Admin creates the account through `POST /users`. Only an admin action can make a teacher account `active`, so no teacher gets access without administrator approval. The account is created with `must_change_password = true` and a one-time setup link (or temporary password shown once). Admin can suspend or reactivate. The design's "Teacher" option on the Register tab is removed. |
| Student | Can self-register **only if a matching student record exists** (see below). |

**Confirmed (revision 3):** an account that an Admin creates for a teacher is automatically approved and becomes `active` at creation. No separate approval step follows. Teachers cannot register themselves. If you later want teachers to request access, that is a new feature and not part of this plan.

**Student self-registration flow:**

1. The form asks for **Student ID** (`student_code`), **registered email**, password and confirmation. The name comes from the student record.
2. The server normalises both values and looks for **one** `students` record where `student_code` and the lower-cased `email` **both** match, `status = active` and `user_id` is empty.
3. If there is no match, the response is the same generic message as for any other failure ("We could not verify your details. Contact your institution."). The response never says which part failed.
4. If matched, a `users` record is created with `role = student` and `account_status = pending_verification`, and a one-time **verification link** is sent to the registered email on the student record (never to an address typed in the form).
5. `POST /auth/verify-email` with the token activates the account and sets `students.user_id` in one atomic update that only succeeds if `user_id` is still empty (backed by a unique sparse index).
6. Login is blocked until verification is complete.

**Why email verification is included:** a Student ID and an email address are not secret. Matching them proves only that the person knows both values. Sending the link to the stored address proves ownership of that mailbox. This depends on email delivery (D-02).

**Further rules:** registration is rate-limited per IP and per `student_code`; verification tokens are random, stored hashed, expire after 24 hours and work once; re-submitting registration for a `pending_verification` account re-sends the link; students created by a teacher or by import cannot log in until they register; an inactive student record cannot register.

### 4.4.3 D-03 Study hours and class participation (approved)

| Aspect | Study hours | Class participation |
|---|---|---|
| Recorded by | The student, for their own record only | A teacher assigned to the class |
| Source value stored | `student_self_report` | `teacher_observation` |
| Metric key | `study_hours_per_week` | `class_participation` |
| Reporting period | One ISO week, Monday to Sunday (`period_start`, `period_end`) | One calendar month, per class and subject |
| Valid values | Number, 0 to 80, in steps of 0.5 | Whole number, 0 to 100 |
| Uniqueness | One value per student per week | One value per student, class, subject and month; saving again updates it |
| Entry window | Current week and the previous week. Never a future week. | Current month and the previous month. Never a future month. |
| Edits | Student can edit until the end of the following week. Later changes are admin corrections (`admin_correction`), audited. | Teacher can edit inside the window. Later changes are admin corrections. |
| Extra checks | Values above 60 trigger a "please confirm" prompt in the UI | Rubric shown beside the field (suggested: 0–39 rarely participates, 40–59 occasionally, 60–79 regularly, 80–100 consistently; the institution may adjust the wording) |
| Used for prediction | Mean of up to the last 4 weekly reports in the selected term (at least 1 required) | Mean across the student's class-subject records for the latest period that has data |
| If missing | Pre-fill is empty. The teacher can type a value for that one prediction only. It is stored in the prediction snapshot with source `manual_entry`. It is not saved as an engagement record. | Same |

Every engagement record stores: `student_id`, `metric`, `value`, `period_start`, `period_end`, `term_id`, optional `class_id` and `subject_id` (required for participation), `source`, `recorded_by`, `recorded_at`, `updated_at`, `revision`. Prior values of edited records are kept in `audit_logs`. Every prediction stores a `feature_provenance` entry per input (source, period, number of records averaged).

**Screens to design (not in the Stitch export):** a "Log study hours" card with weekly history on the Student Dashboard, and a participation grid (class, subject, month, student list with 0–100 inputs, Save) for teachers. Both reuse existing components.

**Limitations to document in the model card:** study hours are self-reported and can be inaccurate or biased; participation is a subjective teacher score; the training dataset's definition of these inputs must match these definitions (checked in Phase 8).

### 4.4.4 D-04 Performance classification and risk severity (approved)

Thresholds 50 and 70, a separate risk level, a documented scoring policy and Admin-configurable values are specified in [Section 4.2](#42-canonical-definitions).

### 4.4.5 D-15 Dataset selection (pending until Phase 8)

**No dataset is selected, preferred or assumed.** The earlier plan named candidate dataset families; those names are only starting points for the search, and nothing about their contents has been verified. The "synthetic columns" option from revision 1 is **removed**: missing academic data is never fabricated.

Each candidate is scored in a **Dataset Evaluation Report** (`docs/ml/dataset_evaluation.md`) before any selection. Every item below needs evidence (counts, tables, plots, links), not impressions.

| Check | What must be verified |
|---|---|
| Feature availability | For each of the six PRD features, the exact dataset column, unit and meaning, or "absent". A column with a different meaning (for example a coded study-time band instead of hours) is recorded as a mismatch, not as a match. |
| Target variable | Present; what it measures (final exam mark, grade, pass/fail); scale; whether it can be expressed as marks 0–100; whether the 50 / 70 category thresholds can be applied honestly. |
| Number of records | Rows before and after cleaning; rows per class after thresholding; number of distinct students if repeated rows exist. |
| Missing values | Percentage per column; pattern (random or systematic); how it would be handled; rows dropped. |
| Dataset quality | Duplicates, impossible values, outliers, suspicious uniformity or other signs the data was generated rather than collected, label noise, collection method. |
| Licence and source | Publisher, URL, citation, licence text, whether academic use is permitted, whether it contains personal data, ethical clearance if needed. |
| Suitability: regression | Target has enough spread; features show some relationship with it; no feature that is effectively the target. |
| Suitability: classification | Each of the three classes has enough examples for a stratified split and cross-validation; imbalance is measured. |
| Leakage risk | Columns recorded after the outcome, or derived from it. |
| Population fit | Education level, country, subject, year; how far it differs from the institution Edu.AI serves. |

**Rules that follow:**

- If a PRD feature is absent from the chosen dataset, the model is trained without it. The prediction form is **driven by `feature_schema.json`**, so it shows only the inputs the active model was trained on. The gap is documented as a limitation. Nothing is invented to fill it.
- Engineered features are allowed only if they are computed from real columns **and** can be computed from data the application stores.
- If no candidate passes, Phase 8 stops at Gate G-ML and you decide how to proceed (a different dataset, a smaller feature set, or collecting institutional data). Nothing proceeds on an unverified dataset.
- The selection is recorded in `docs/ml/dataset_card.md` and approved by you at Gate G-ML.

### 4.4.6 D-17 Python version (approved conditionally)

**Approval (revision 3):** Python 3.14 is approved on one condition: the Phase 1 environment verification (`check_env.py`) must pass on this machine. If it fails, no other Python version is adopted automatically. The fallback options below come back to you for a decision.

**Method.** Nothing was installed, upgraded or downgraded. I (a) read what the existing `backend/venv` (Python 3.15.2) imports, (b) ran `pip install --dry-run --only-binary=:all:` against the Python 3.15 and 3.14 targets to see whether binary wheels resolve for the whole stack, and (c) read the Smart App Control state from the registry. The machine has Python 3.15.2 and 3.12.10 installed. Python 3.14 is **not** installed.

| Package | Version resolved | Wheel for Python 3.15 | Wheel for Python 3.14 | Import in the existing 3.15.2 venv |
|---|---|---|---|---|
| FastAPI | 0.168.0 | yes (pure Python) | yes | OK |
| Pydantic (+ core 2.50.5) | 2.14.4 | yes | yes | OK |
| PyMongo | 4.20.3 | yes | yes | OK |
| NumPy | 2.5.5 | yes | yes | OK |
| SciPy | 1.18.1 | yes | yes | OK |
| Pandas | 3.1.2 | yes | yes | **Blocked** |
| scikit-learn | 1.10.0 | yes | yes | **Blocked** |
| SHAP | 0.54.1 | yes (`cp312-abi3` wheel; no `numba` pulled in) | yes | Not installed, not tested |
| Joblib | 1.6.0 | yes (pure Python) | yes | OK |

**Finding.** Importing `pandas` and `scikit-learn` in the current venv fails with *"DLL load failed … An Application Control policy has blocked this file"* (`pandas._libs.join`, `sklearn.__check_build._check_build`). **Smart App Control is switched on** (`VerifiedAndReputablePolicyState = 1`). It judges each compiled file by signature and cloud reputation, and it has no per-application allow list. NumPy, SciPy and PyMongo load. So all packages are *available* for Python 3.15, but the stack **does not pass a smoke test on this machine**, and the cause is the machine policy acting on those specific files, not a missing wheel.

**Not tested:** fitting and saving a scikit-learn model, a FastAPI `TestClient` request (needs `httpx`, not installed), SHAP import and `TreeExplainer`. These cannot run until pandas and scikit-learn can load.

**Recommendation (per your rule).** Do not keep Python 3.15.2 as the project interpreter, because the smoke test did not pass. Use **Python 3.14**. This does not happen automatically. It needs your approval to install Python 3.14 and to create a new venv in Phase 1.

**Caveat.** Smart App Control checks each file, so the Python 3.14 builds of pandas and scikit-learn could be blocked as well. Public reports describe the same block on pandas under other Python versions. Whether 3.14 passes is unknown until it is tested.

**Phase 1 environment gate (planned):**

1. With your approval, install Python 3.14 and create a new virtual environment (the current one is not touched).
2. Install pinned requirements.
3. Run `backend/scripts/check_env.py`, which imports every package in the stack, fits and saves a small scikit-learn pipeline and reloads it, runs a SHAP explanation on a tiny tree model, starts a FastAPI test client request, constructs a PyMongo async client, and hashes a password.
4. **Pass:** continue on Python 3.14. **Fail:** stop and choose one of the following (your decision):
   - Develop the backend and ML inside WSL2 or Docker (Linux binaries are not subject to Smart App Control), and keep the React frontend on Windows.
   - Train models in a cloud notebook and run the API in a Linux container.
   - Change Smart App Control yourself. This weakens the machine's protection; older Windows builds reportedly could not re-enable it afterwards without a reset, and newer builds may allow it. Check your Windows build before choosing this.

### 4.4.7 D-02 Email delivery service (provider pending)

**Decided:** the system needs outbound email for three flows: student email verification (D-01), password reset, and the one-time setup link for admin-created teacher accounts.

**Pending:** which provider or mail server sends it.

**How the plan avoids being blocked:**

- `utils/emailer.py` has a pluggable backend chosen by the `EMAIL_BACKEND` setting: `log` (writes the message and link to the server log) or `smtp` (standard SMTP host, port, user, password from environment variables). No provider-specific code is written.
- Phases 1 to 3 are built and tested with `log`. Unit and API tests assert that the right email would be sent and that the link works.
- The provider is needed **before end-to-end testing of registration and password reset with real mailboxes** (end of Phase 3 at the latest) and before UAT and the demo.

**What to decide when you choose a provider:** sender address and domain (and whether it can be authenticated so mail does not land in spam), SMTP access or API, daily sending limits and cost, whether messages reach student mailboxes (including institutional ones), and where credentials will be stored (environment variables only).

## 4.5 Technology conflicts

| Item | Finding | Recommendation |
|---|---|---|
| Database driver | Selected: PyMongo Async. Installed: `motor 3.7.1` and `pymongo 4.20.3`. | Use `pymongo.AsyncMongoClient`. Do not use Motor. Leave Motor out of the new `requirements.txt`. |
| Password hashing | `passlib 1.9.6` and `bcrypt 5.1.0` installed. PRD: Argon2 or bcrypt. | Call `bcrypt` directly (reject passwords over 72 bytes), or use Argon2id. Verify `passlib` with this bcrypt version before relying on it; it has had compatibility problems with recent bcrypt releases. |
| JWT library | `python-jose 3.5.0` installed. | Prefer `PyJWT`. python-jose has a weaker maintenance record. Replacing an installed package needs your approval. |
| SHAP | Not installed. The dry-run resolved `shap 0.54.1` as an abi3 wheel for Python 3.14 and 3.15 without `numba`. | Install and test in the Phase 1 environment gate. Fallback methods remain in 13.9. |
| Excel import | No `openpyxl`. | Add (Phase 13). |
| PDF export | No PDF library. | Add `reportlab` (Phase 13). |
| Tailwind | Not installed in `frontend/`. | Add (Phase 2). |
| Python and native extensions | Smart App Control blocks `pandas` and `scikit-learn` binaries in the current venv. | D-17, Section 4.4.6. |
| venv path | `pyvenv.cfg` references a different directory. | Create a new venv in Phase 1. |

## 4.6 Phase 1 blockers

**No remaining decision blocks Phase 1.** Phase 1 needs one approval and two actions from you, and starts with one conditional installation.

| # | Item | Type | Blocks Phase 1? | Detail |
|---|---|---|---|---|
| 1 | Your explicit go-ahead for Phase 1 | Approval | Yes, by your instruction | Required before any file, package or interpreter is created or installed. |
| 2 | Install Python 3.14 | Conditional step (D-17) | No. It is the first task in Phase 1. | Not installed now. The machine has 3.15.2 and 3.12.10. The result of `check_env.py` decides whether the project continues on 3.14. |
| 3 | MongoDB Atlas cluster, database user, network access and connection string | Your action | **Partly.** It blocks only the database connectivity task and the database check in `/health`. | No local MongoDB, Docker or `mongod` was found, so there is no local substitute. Put the connection string in `backend/.env` yourself. Do not paste it into chat. |
| 4 | GitHub repository and remote | Your action | No | The local repository is on `main` with no commits and no remote. Local commits can start immediately. Pushing needs the remote. |
| 5 | D-02 email provider | Pending decision | No | Phase 1 only creates the pluggable email module with a `log` backend. |
| 6 | D-05 to D-14 | Proposed defaults | No | None is used in Phase 1. Needed-by phases are in 4.4.1. |
| 7 | D-15 dataset | Pending | No | Phase 8. |

**Tooling found (read-only checks):** Node 26.13.1, npm 11.20, WSL available, Docker not found.

**Risks to watch in Phase 1:**

- Smart App Control may also block native binaries used by frontend tooling. The frontend build has not been run on this machine yet. Phase 1 runs `npm run build` and records the result. If tooling is blocked, the same fallback options apply (WSL2 or a decision from you).
- Node 26 is new. Compatibility with the pinned frontend packages is confirmed only by the build in Phase 1.

---

# 5. Confirmed Technology Stack

The baseline you specified is kept without replacement. Additions are limited to what the PRD itself requires (Excel parsing, PDF export, testing).

| Layer | Technology | Status |
|---|---|---|
| Frontend | React 19, Vite 8, React Router 7, Axios, Recharts 3, Lucide React | Installed in `frontend/` |
| Styling | Tailwind CSS | **To add** |
| Backend | Python, FastAPI, Uvicorn, Pydantic v2, pydantic-settings | Installed |
| DB driver | PyMongo Async (`AsyncMongoClient`) | Installed (`pymongo 4.20.3`) |
| Database | MongoDB Atlas | Account/cluster needed |
| Auth | JWT, bcrypt or Argon2, RBAC via FastAPI dependencies | See 4.5 |
| ML | scikit-learn, pandas, NumPy, SciPy, Joblib | Installed, but pandas and scikit-learn are blocked at import on this machine (4.4.6) |
| Explainability | SHAP (with documented fallback) | Wheel resolves for Python 3.14 and 3.15 (dry-run). Runtime untested. |
| File import / export | `openpyxl`, `reportlab`, stdlib `csv` | **To add** |
| Testing | Pytest, pytest-asyncio, HTTPX; Vitest + React Testing Library | **To add** |
| Tooling | Kiro, Google Stitch export (reference), Git + GitHub | — |

---

# 6. System Architecture

## 6.1 Overall

A **three-tier modular monolith**:

1. **Frontend SPA** (React) served as static files.
2. **Backend API** (single FastAPI application) with layered modules: routers → services → repositories. It also hosts the ML **inference** service, which loads trained model files at startup.
3. **Data tier:** MongoDB Atlas for application data; versioned model files (`.joblib` + JSON metadata) on disk beside the backend.

ML **training** is offline: scripts and notebooks in `ml/` produce artifacts. The API never trains. This satisfies NFR-03 (separate training and inference) without a second service.

## 6.2 Frontend architecture

- **Routing:** React Router with a `ProtectedRoute` (requires login) and `RoleRoute` (requires role). One `AppShell` (sidebar + top bar + breadcrumbs) wraps authenticated pages. Nav items are filtered by role.
- **Structure:** feature folders (`features/students`, `features/attendance`, …), each with pages, components, hooks and an API module. Shared UI primitives (`Button`, `Card`, `Badge`, `DataTable`, `Input`, `Select`, `Modal`, `Tabs`, `Toast`, `KpiCard`, `EmptyState`, `Skeleton`) live in `components/ui`; chart wrappers in `components/charts`.
- **State:** server state fetched through small custom hooks over Axios (loading, error, refetch). Auth state in a React context. No Redux. (Optional: TanStack Query if hooks get repetitive; not required.)
- **API layer:** one Axios instance with `baseURL = VITE_API_BASE_URL`, a request interceptor that adds `Authorization: Bearer`, and a response interceptor that maps the standard error envelope and handles 401 (clear session, redirect to login).
- **Design system:** Tailwind theme carries the `DESIGN.md` tokens; Inter via package; Lucide icons; Recharts charts styled to the design (dashed `#E2E8F0`-style gridlines, white tooltip cards).

## 6.3 Backend architecture

```
router (HTTP, validation, auth dependency)
   └─ service (business rules, permissions beyond role, orchestration)
        └─ repository (MongoDB queries only)
```

- **Schemas:** Pydantic models per module for requests and responses; ObjectIds are serialised to strings.
- **Core:** settings (env), security (hashing, JWT), dependencies (`get_current_user`, `require_roles`), error handlers (single envelope), logging.
- **Scoping rules enforced in services:** a Teacher sees only classes where their user id is in `classes.teacher_ids`; a Student sees only the record whose `user_id` is theirs.
- **Pagination:** `page`, `page_size` (max 100) on every list; response `{items, total, page, page_size}`.
- **Error envelope:** `{"error": {"code": "...", "message": "...", "details": [...]}}`.

## 6.4 Database architecture

MongoDB with references by ObjectId (as the PRD requires). Embedding is used only for small, always-read-together data (e.g. the prediction input snapshot and explanation inside a prediction document). Details in [Section 9](#9-database-architecture).

## 6.5 Authentication architecture

**Status:** approved in revision 3 (D-16).

| Aspect | Design |
|---|---|
| Password storage | bcrypt (cost 12 or higher; reject passwords over 72 bytes) or Argon2id. Hash never returned by any endpoint or written to logs. |
| Password policy | At least 8 characters, a letter and a number. Checked on register, reset, change and admin-set. |
| Token | JWT signed with **HS256 only**. Claims: `sub` (user id), `jti` (random UUID), `iat`, `exp`, `iss`, `aud`. `role` is included for the client but **never trusted for authorization**. |
| Secret | At least 32 random bytes from the environment. Changing it invalidates every token. |
| Lifetime | 60 minutes (`JWT_EXPIRE_MINUTES`). No refresh endpoint (the PRD has none), so the user signs in again after expiry. |
| Transport | `Authorization: Bearer` header over HTTPS. No cookies, so there is no CSRF exposure. |
| Client storage | `sessionStorage` by default (cleared when the tab closes). `localStorage` only when the user ticks "Remember me" (the design has this checkbox). Never logged. |
| Authorization | `require_roles(...)` on each route, using the role **loaded from the database on each request**, plus ownership or class-scope checks in services. The frontend hides links, the backend decides. |
| Account states | `active`, `pending_verification`, `inactive`. Only `active` can sign in. |
| Reset and verification tokens | 32 random bytes (`secrets.token_urlsafe`), stored as a SHA-256 hash inside the user document, single use, compared with `hmac.compare_digest`. Reset expires in 30 minutes, email verification in 24 hours. |
| Abuse controls | Login: 5 failures in 15 minutes locks that email for 15 minutes (`failed_login_count`, `locked_until`). Registration, forgot-password and verify-email are rate-limited per IP. All failure messages are generic. |

### Request validation order (every protected request)

1. Read the bearer token. If it is missing or malformed, return 401.
2. Verify the signature with the algorithm pinned to HS256, then `exp` (30 seconds of clock leeway), `iss` and `aud`. Any failure returns 401.
3. Look up `jti` in `revoked_tokens`. If found, return 401. **If the database is unavailable, return 503 and do not allow the request** (fail closed).
4. Load the user. The user must exist and be `active`.
5. Reject if the token's `iat` is earlier than the user's `tokens_valid_after`.
6. Use the role from the user document for the permission check.

### Logout and revocation

- `POST /auth/logout` requires a valid token (steps 1–5). It revokes **only the presented token**: it upserts `{jti, user_id, expires_at = token exp, revoked_at}` into `revoked_tokens`. It never takes a `jti` from the request body, so one user cannot revoke another's session.
- It is idempotent and returns 204 even if the token was already revoked. The client then clears its stored token.
- `revoked_tokens` has a TTL index on `expires_at`, so the collection holds only tokens that could still be used (at most 60 minutes old). It stays small and needs no cleanup job.
- The check runs against the database on every request, so revocation takes effect immediately and works with more than one backend instance. No in-memory cache is used, because a cache would delay revocation.
- **Events that invalidate all of a user's tokens** (set `users.tokens_valid_after = now`): password change, password reset, role change, deactivation, and an Admin "sign out this user" action. After a password change the response includes a new token so the current session continues.
- Tokens and passwords are never written to logs or audit entries.

### Review of the revision 1 design

| # | Weakness found | Fix |
|---|---|---|
| 1 | Only per-token revocation. A password change or deactivation would leave existing tokens valid until they expire. | `tokens_valid_after` on the user, compared with `iat`. |
| 2 | The role came from the token, so a demoted user would keep the old role for up to an hour. | Role is read from the database on every request. |
| 3 | Behaviour when the revocation lookup fails was not stated. | Fail closed with 503. |
| 4 | Algorithm pinning, issuer and audience checks were not stated. | HS256 only, `iss` and `aud` required. |
| 5 | `localStorage` was the default store. | `sessionStorage` by default, `localStorage` only for "Remember me". |
| 6 | Logout could be read as "revoke any jti". | It revokes only the token that authenticated the request. |
| 7 | Reset tokens lived in a separate collection. | Hashed token embedded in the user document (one active token per user, new requests replace the old one). |

**Remaining limits (accepted for an FYP):** a stolen token works until it expires or is revoked; the 60-minute lifetime without refresh means frequent sign-ins; XSS remains the main risk of storing a token in browser storage (mitigated by a CSP, no raw HTML rendering, dependency audits).

## 6.6 ML architecture

- **`ml/` (offline):** data → clean → features → train → evaluate → explain → export artifacts under `ml/artifacts/<version>/`.
- **Artifact:** one scikit-learn `Pipeline` per model (preprocessing + estimator), using only built-in scikit-learn transformers so the backend can unpickle it without importing project code. Also `metadata.json` (version, date, dataset id, feature list and order, ranges, thresholds, library versions), `metrics.json`, `feature_schema.json`.
- **Backend inference service:** loads artifacts once at startup (`MODEL_ARTIFACT_DIR`, `MODEL_VERSION`), validates input against `feature_schema.json`, runs prediction in a thread pool so the event loop is not blocked (NFR-02), computes explanation, derives risk level, stores the prediction.
- **Models:** one regressor (expected marks), one classifier (category + probabilities).

## 6.7 API communication

REST over HTTPS, JSON, `/api/v1` prefix, CORS limited to the frontend origin(s), OpenAPI docs at `/docs` (disabled or protected in production). File uploads use `multipart/form-data`; report downloads use `Content-Disposition` attachments.

## 6.8 Data flow summary

1. User logs in → JWT.
2. Teacher records attendance/marks → services validate → MongoDB.
3. Dashboards and analytics → aggregation queries scoped by role.
4. Prediction request → feature pre-fill from records (+ teacher edits) → inference service → prediction stored with snapshot, explanation, model version.
5. Risk result flags student → at-risk list and notification → teacher logs intervention → later predictions show the effect.

---

# 7. Mermaid Diagrams

## 7.1 High-level system architecture

```mermaid
flowchart LR
    subgraph Client["Browser"]
        SPA["React SPA<br/>Vite + Tailwind + Recharts"]
    end

    subgraph API["FastAPI application (single service)"]
        RT["Routers /api/v1"]
        AUTH["Auth and RBAC dependencies"]
        SVC["Services<br/>students, attendance, academics,<br/>analytics, interventions, import, reports"]
        PRED["Prediction service<br/>(inference + explanation)"]
        REPO["Repositories<br/>PyMongo Async"]
    end

    subgraph Data["Data tier"]
        DB[("MongoDB Atlas")]
        ART[["Model artifacts<br/>.joblib + metadata.json"]]
    end

    subgraph Offline["Offline ML workspace (ml/)"]
        DS["Dataset"] --> TRAIN["Preprocess, train,<br/>evaluate, explain"]
        TRAIN --> ART
    end

    SPA -- "HTTPS JSON + JWT" --> RT
    RT --> AUTH --> SVC
    SVC --> REPO --> DB
    SVC --> PRED
    PRED -- "load at startup" --> ART
    PRED --> REPO
```

## 7.2 Authentication workflow

```mermaid
sequenceDiagram
    actor U as User
    participant FE as React app
    participant API as FastAPI
    participant DB as MongoDB

    U->>FE: Enter email and password
    FE->>API: POST /auth/login
    API->>DB: Find user by email
    DB-->>API: User document
    API->>API: Verify hash, check account_status = active
    alt valid
        API-->>FE: 200 access_token, user profile
        FE->>FE: Store token, set auth context
        FE->>API: GET /auth/me (Bearer token)
        API->>API: Verify signature, expiry, issuer, audience
        API->>DB: Check jti not revoked, load user, compare iat with tokens_valid_after
        API-->>FE: user + role
        FE->>U: Redirect to role dashboard
    else invalid or inactive
        API-->>FE: 401 or 403 error envelope
        FE->>U: Show generic error
    end

    U->>FE: Click Sign Out
    FE->>API: POST /auth/logout (Bearer token)
    API->>API: Verify the token like any request
    API->>DB: Upsert this token's jti into revoked_tokens (TTL = token expiry)
    API-->>FE: 204 (also when already revoked)
    FE->>FE: Clear stored token, go to login

    Note over FE,API: Any later 401 clears the session and redirects to login.
    Note over API: Every protected route runs a role check, and teachers and students are also scoped by ownership.
```

## 7.3 Academic data management workflow

```mermaid
flowchart TD
    A["Admin creates departments, subjects,<br/>terms, classes, teachers"] --> B["Teacher or Admin creates student<br/>(or bulk import)"]
    B --> C["Student assigned to class and semester"]
    C --> D1["Teacher records attendance<br/>(class + subject + date)"]
    C --> D2["Teacher creates assignment,<br/>enters scores"]
    C --> D3["Teacher creates examination,<br/>enters marks"]
    C --> D4["Student reports weekly study hours,<br/>teacher records participation"]
    D1 --> E[("MongoDB")]
    D2 --> E
    D3 --> E
    D4 --> E
    E --> F["Aggregations: dashboards,<br/>analytics, attendance %"]
    E --> G["Feature pre-fill for prediction"]
    F --> H["Teacher, Admin and Student<br/>see scoped views"]
    G --> I["Prediction (Section 7.4)"]
    I --> J["At-risk list and notifications"]
    J --> K["Teacher logs intervention"]
    K --> D1
```

## 7.4 Machine learning prediction workflow

```mermaid
sequenceDiagram
    actor T as Teacher
    participant FE as React app
    participant API as FastAPI
    participant PS as Prediction service
    participant M as Model artifacts
    participant DB as MongoDB

    T->>FE: Select student and term
    FE->>API: GET /predictions/features/{student_id}?term=...
    API->>DB: Aggregate attendance, assignments, quizzes, previous marks, engagement
    API-->>FE: Pre-filled feature values + missing-value flags
    T->>FE: Review or edit values, click Generate Prediction
    FE->>API: POST /predictions/predict
    API->>PS: Validated features
    PS->>PS: Check ranges against feature_schema.json
    PS->>M: Regressor pipeline predict()
    PS->>M: Classifier pipeline predict_proba()
    PS->>PS: Explain (SHAP or fallback), compute risk score and risk level
    PS->>DB: Insert prediction (snapshot, outputs, explanation, model_version)
    PS-->>API: Result
    API-->>FE: marks, category, risk, confidence, contributions, disclaimer
    FE->>T: Show result and "Why this prediction?"
    opt category is At Risk
        API->>DB: Create notification for teacher
    end
```

## 7.5 Database relationship overview

```mermaid
erDiagram
    USERS ||--o| STUDENTS : "linked after email verification (user_id)"
    DEPARTMENTS ||--o{ STUDENTS : has
    DEPARTMENTS ||--o{ SUBJECTS : offers
    DEPARTMENTS ||--o{ CLASSES : has
    CLASSES ||--o{ STUDENTS : enrolls
    USERS }o--o{ CLASSES : "teacher_ids"
    SUBJECTS }o--o{ CLASSES : "subject_ids"
    ACADEMIC_TERMS ||--o{ ATTENDANCE : scopes
    STUDENTS ||--o{ ATTENDANCE : has
    SUBJECTS ||--o{ ATTENDANCE : for
    CLASSES ||--o{ ASSIGNMENTS : has
    SUBJECTS ||--o{ ASSIGNMENTS : for
    CLASSES ||--o{ ACADEMIC_RECORDS : has
    SUBJECTS ||--o{ ACADEMIC_RECORDS : for
    STUDENTS ||--o{ ACADEMIC_RECORDS : has
    STUDENTS ||--o{ STUDENT_ENGAGEMENT : has
    ACADEMIC_TERMS ||--o{ STUDENT_ENGAGEMENT : scopes
    STUDENTS ||--o{ PREDICTIONS : has
    STUDENTS ||--o{ INTERVENTIONS : has
    USERS ||--o{ INTERVENTIONS : "created by teacher"
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ AUDIT_LOGS : performs
    USERS ||--o{ REVOKED_TOKENS : "logout or admin revoke"
    ASSIGNMENTS {
        string title
        array scores "embedded: student_id, marks_obtained, submitted_at"
    }
    USERS {
        string email
        object password_reset "embedded hashed token"
        object email_verification "embedded hashed token"
        date tokens_valid_after
    }
    SYSTEM_SETTINGS {
        object category_thresholds
        object risk_policy
        object attendance
    }
```

Embedded instead of separate collections: assignment scores (in `assignments`), reset and verification tokens (in `users`). Model metrics are read from the artifact files. `SYSTEM_SETTINGS` is a single document with no relationships.

---

# 8. Recommended Project Folder Structure

Existing items are marked `(exists)`. Nothing is duplicated; new folders go inside the existing `frontend/`, `backend/`, `ml/` and `docs/`. `design-preference/` and `PRD.MD` stay untouched.

## 8.1 Tree

```
Edu.AI/
├── .gitignore                    (new; ignores venv, node_modules, .env, ml/data/raw, __pycache__)
├── README.md                     (new; setup and run instructions)
├── PRD.MD                        (exists, read-only)
├── implementation_plan.md        (this document)
├── design-preference/            (exists, read-only reference)
│
├── docs/                         (exists, empty)
│   ├── api/                      API notes, Postman/HTTP collection
│   ├── architecture/             exported diagrams
│   ├── ml/                       dataset card, model card, evaluation report
│   ├── testing/                  test plan, UAT checklist, results
│   └── user-guide/               role-based user guide, deployment guide
│
├── frontend/                     (exists: Vite + React template)
│   ├── .env.example              VITE_API_BASE_URL
│   ├── index.html
│   ├── vite.config.js            (modify: add Tailwind plugin, dev proxy)
│   └── src/
│       ├── main.jsx              (modify)
│       ├── App.jsx               (replace template content with router mount)
│       ├── index.css             (replace: Tailwind import + design tokens)
│       ├── app/                  router.jsx, providers, route guards, nav config
│       ├── api/                  axios client, one module per backend area
│       ├── components/
│       │   ├── ui/               Button, Card, Badge, Input, Select, Modal, Tabs, Toast, DataTable, KpiCard…
│       │   ├── charts/           Recharts wrappers (BarChartCard, LineChartCard, ScatterCard, DonutScore…)
│       │   └── layout/           AppShell, Sidebar, Topbar, Breadcrumbs, PageHeader
│       ├── features/
│       │   ├── auth/             login, register, forgot/reset, profile, change password
│       │   ├── dashboard/        admin, teacher, student dashboards
│       │   ├── students/         directory, profile, form modal
│       │   ├── classes/          classes, subjects, departments, terms (admin)
│       │   ├── attendance/
│       │   ├── assessments/      assignments + examinations + marks entry
│       │   ├── analytics/
│       │   ├── predictions/      predict form, results, explanation, history, model metrics
│       │   ├── engagement/       student study-hours log, teacher participation grid
│       │   ├── risk/             at-risk dashboard
│       │   ├── interventions/
│       │   ├── imports/          bulk import wizard
│       │   ├── reports/
│       │   ├── users/            admin user/teacher management
│       │   ├── notifications/
│       │   └── settings/
│       ├── hooks/                useAuth, useFetch, usePagination, useDebounce
│       ├── lib/                  formatters, constants (risk map), icon map, validators
│       ├── assets/               (exists; remove template images when replaced)
│       └── tests/                Vitest setup, MSW handlers
│
├── backend/                      (exists: only venv/)
│   ├── .env.example              MONGODB_URI, DB_NAME, JWT_SECRET, CORS_ORIGINS, MODEL_ARTIFACT_DIR, SMTP_*, DEMO_MODE
│   ├── requirements.txt          pinned runtime deps
│   ├── requirements-dev.txt      pytest, httpx, etc.
│   ├── pytest.ini
│   ├── venv/                     (exists; recreate, not committed)
│   ├── scripts/
│   │   ├── create_indexes.py
│   │   ├── seed_demo_data.py     clearly labelled synthetic data
│   │   └── create_admin.py
│   ├── app/
│   │   ├── main.py               app factory, CORS, startup (DB, indexes check, model load)
│   │   ├── core/                 config.py, security.py, deps.py, errors.py, logging.py, pagination.py
│   │   ├── db/                   client.py, indexes.py, utils.py (ObjectId helpers)
│   │   ├── schemas/              Pydantic request/response models per module
│   │   ├── repositories/         MongoDB access per collection
│   │   ├── services/             business logic per module
│   │   ├── routers/              one router per module, mounted under /api/v1
│   │   ├── ml/                   model_loader.py, features.py, inference.py, explain.py, risk.py
│   │   └── utils/                csv_excel.py, pdf_reports.py, emailer.py
│   └── tests/
│       ├── unit/  integration/  security/  conftest.py
│
├── ml/                           (exists, empty)
│   ├── README.md                 how to reproduce training
│   ├── requirements.txt          notebooks/plots deps (jupyter, matplotlib, seaborn, shap)
│   ├── data/
│   │   ├── raw/                  original dataset (not committed if large or licence-restricted)
│   │   ├── interim/
│   │   └── processed/            train/val/test splits
│   ├── notebooks/                01_eda.ipynb, 02_experiments.ipynb
│   ├── src/                      config.py, load_data.py, clean.py, features.py, split.py,
│   │                             train_regression.py, train_classification.py, evaluate.py,
│   │                             explain.py, export_artifacts.py
│   ├── artifacts/
│   │   └── v1.0.0/               regressor.joblib, classifier.joblib, metadata.json,
│   │                             metrics.json, feature_schema.json
│   ├── reports/                  figures, metrics tables, confusion matrices
│   └── tests/                    pipeline and leakage tests
```

## 8.2 Responsibilities of key locations

| Location | Responsibility |
|---|---|
| `frontend/src/app/` | Route table, role guards, navigation config per role. |
| `frontend/src/components/ui` | Design-system primitives implementing `DESIGN.md`. No business logic. |
| `frontend/src/features/*` | Everything for one module: pages, local components, API calls, hooks. |
| `backend/app/routers` | HTTP only: parse, authorize, call service, shape response. |
| `backend/app/services` | Business rules (attendance %, scope checks, risk rules, import validation). |
| `backend/app/repositories` | The only layer that touches MongoDB. |
| `backend/app/ml` | Inference only. No training code. |
| `ml/src` | Training and evaluation, never imported by the API. |
| `ml/artifacts/<version>` | Immutable, versioned model output. The API reads from here (path via env). |
| `docs/` | Dataset card, model card, API notes, test reports, user guide for the FYP report. |

## 8.3 Navigation by role (resolves D-10)

Labels follow the design's sidebar. A dash means the item is not shown.

| Nav item (design label) | Admin | Teacher | Student |
|---|---|---|---|
| Dashboard | ✔ admin view | ✔ teacher view | ✔ student view |
| Students | ✔ all | ✔ own classes | — (own profile via user menu) |
| Classes | ✔ manage | ✔ my classes (read) | — |
| Attendance | ✔ view | ✔ record | ✔ own, read-only |
| Assignments | ✔ view | ✔ manage | ✔ own, read-only |
| Examinations | ✔ view | ✔ manage | ✔ own, read-only |
| Performance Analytics | ✔ institution | ✔ own classes | ✔ own progress |
| ML Predictions | ✔ view | ✔ generate | ✔ own history (read-only) |
| At-Risk Students | ✔ | ✔ own classes | — |
| Interventions *(new item; PRD §12.2)* | ✔ view | ✔ manage | ✔ own recommendations |
| Reports | ✔ | ✔ own classes | — |
| Users and Teachers *(new item)* | ✔ | — | — |
| Settings | ✔ system + profile | ✔ profile | ✔ profile |
| Notifications (bell) | ✔ | ✔ | ✔ |

Items marked "new item" are not in the exported sidebar and must be designed (Section 3, I-01, I-02, F-05).

---

# 9. Database Architecture

MongoDB Atlas, one database (`eduai`; `eduai_test` for tests). **16 collections.** Revision 1 proposed 21; five were removed because an embedded field, a derived value or a file does the same job (Section 9.0).

**Conventions:** `_id` is `ObjectId`. References are `ObjectId` fields named `<thing>_id`. Timestamps are UTC `Date`. `created_at` and `updated_at` on every mutable collection. Enumerations are validated in Pydantic and, where useful, by Mongo `$jsonSchema` validators created in `create_indexes.py`. Academic data is never hard-deleted; status fields are used instead.

## 9.0 Collection review

**Rule applied:** a collection exists only if a PRD requirement needs it, or an architectural necessity is stated here. Everything else is embedded, derived, or read from files.

### Approval and conditions (D-18, revision 3)

The 16-collection design is approved, subject to these documented conditions:

1. Embedded assignment scores are capped at 300 per assignment, enforced by validation.
2. `notifications` is priority P2. It may be removed without affecting any other module.
3. All indexes, including the TTL indexes on `revoked_tokens` and `notifications`, are created by `scripts/create_indexes.py` and verified by a test.
4. `student_engagement` stores period and source on every record (D-03) and follows the validation rules in Section 4.4.3.
5. `revoked_tokens` is checked on every request and fails closed (Section 6.5).
6. The business ID field is `student_code`, not `student_id` (P-07).
7. Exam scheduling is not supported in v1 (no `examinations` collection).
8. No collection is added or removed without updating this section and getting your approval.

### Kept: PRD collections (8, marked ★)

| Collection | PRD basis |
|---|---|
| ★ `users` | §9.1, FR-01 |
| ★ `students` | §9.2, FR-03 |
| ★ `classes` | §9.3 |
| ★ `academic_records` | §9.4, FR-04 |
| ★ `attendance` | §9.5, FR-05 |
| ★ `assignments` | §9.6, FR-06 (now holds embedded scores, as §9.6 describes) |
| ★ `predictions` | §9.7, FR-07, FR-14 |
| ★ `interventions` | §9.8, FR-15 |

### Added and justified (8)

| Collection | Justification | Alternative considered |
|---|---|---|
| `departments` | PRD §4.1: admin manages departments. Referenced by students, classes, subjects; needed for department filters and the department-wise chart. | Free-text field. Rejected: spelling differences break filters and analytics. |
| `subjects` | PRD §4.1: admin manages subjects. `academic_records.subject_id` already assumes it. | None practical. |
| `academic_terms` | PRD §4.1: admin manages semesters. Gives attendance, engagement, analytics and predictions a dated period (D-14). | Derive from `academic_year` strings. Rejected: no start and end dates. |
| `student_engagement` | PRD FR-07 inputs (study hours, participation) have no other home. Approved D-03 requires period and source per value. | Fields on `students`. Rejected: values change weekly or monthly, and history and source would be lost. |
| `notifications` | PRD §12.2 lists a Notifications page; FR-10 flags students for teachers. **Priority P2:** if cut, remove this collection and the bell badge. | Compute on read. Rejected: read state needs storage. |
| `audit_logs` | PRD §4.1 "monitor platform activities"; NFR-01 and NFR-05; feeds the admin "Recent Activities" panel and engagement edit history. | Application log files only. Rejected: Admin must query it in the app. |
| `system_settings` | PRD §4.1 "manage system configurations". Holds D-04 thresholds and the risk policy (single document). | Environment variables. Rejected: Admin must edit values without redeploying. |
| `revoked_tokens` | **Architectural necessity.** PRD FR-01 requires logout; JWTs are stateless, so logout needs a server-side denylist. TTL keeps it tiny (Section 6.5). | Short tokens only. Rejected: logout would not work. |

### Removed from the revision 1 proposal (5)

| Removed | Replaced by | Reason |
|---|---|---|
| `assignment_scores` | `scores[]` array inside `assignments` | PRD §9.6 says assignments store student scores. A class has at most a few hundred students, so each document stays small. A multikey index on `scores.student_id` serves per-student queries. |
| `examinations` | `exam_title`, `exam_date`, `exam_group_id` fields on `academic_records` | The PRD stores results, not exam scheduling. The design's "Scheduled/Upcoming" states are dropped in v1 (documented deviation). |
| `import_jobs` | Stateless import: same endpoint with `mode=preview` or `mode=commit` | The file is validated again on commit, so no stored job is needed. The summary goes to `audit_logs`. |
| `password_reset_tokens` | `password_reset` and `email_verification` sub-documents in `users` | One active token per user; expiry is checked in code. |
| `model_registry` | Artifact files: `metadata.json` and `metrics.json` | Single source of truth, versioned with the model. Predictions store only `model_version`. |

## 9.1 Collections

### ★ `users`
**Purpose:** authentication identity and role.

| Field | Type | Notes |
|---|---|---|
| `full_name` | string | 2–100 chars |
| `email` | string | lower-cased, valid, **unique** |
| `password_hash` | string | never returned |
| `role` | enum | `admin` / `teacher` / `student` |
| `account_status` | enum | `active` / `pending_verification` / `inactive` |
| `must_change_password` | bool | true for admin-created accounts until first change |
| `tokens_valid_after` | date? | tokens with `iat` before this are rejected (Section 6.5) |
| `password_reset` | object? | `{token_hash, expires_at, requested_at}` |
| `email_verification` | object? | `{token_hash, expires_at, sent_at}` (students) |
| `failed_login_count`, `locked_until` | int, date? | login throttle |
| `teacher_profile` | object? | `{employee_id, department_id, designation}` |
| `last_login_at`, `created_at`, `updated_at` | date | |

**Indexes:** unique `email`; `{role:1, account_status:1}`; sparse `password_reset.token_hash`; sparse `email_verification.token_hash`.

### ★ `students`
**Purpose:** student profile and current academic placement.

| Field | Type | Notes |
|---|---|---|
| `student_code` | string | renamed from PRD `student_id` (P-07); `STU-YYYY-NNNN`; unique |
| `user_id` | ObjectId? | → `users`; empty until the student verifies their email (D-01) |
| `full_name`, `email` | string | `email` is the **registered email** used to verify registration; unique |
| `phone`, `address` | string? | contact information (FR-03) |
| `department_id` | ObjectId | → `departments` |
| `program` | string | e.g. "B.Tech CSE" |
| `class_id` | ObjectId | → `classes` |
| `semester` | int | 1–12 |
| `enrollment_date` | date | |
| `status` | enum | `active` / `inactive` |

**Indexes:** unique `student_code`; unique sparse `user_id`; unique `email`; `{class_id:1, status:1}`; `{department_id:1, semester:1}`; text index on `full_name`, `student_code`.

### `departments`
`name` (unique), `code` (unique), `head_user_id?`, `status`.

### `subjects`
`code` (unique), `name`, `department_id`, `credit_hours?`, `status`. Index `department_id`.

### `academic_terms`
`academic_year` ("2025-26"), `term` (`Fall` / `Spring` / `Summer`), `label`, `start_date`, `end_date`, `is_current` (only one true; enforced in the service). Unique `{academic_year, term}`.

### ★ `classes`
| Field | Type | Notes |
|---|---|---|
| `class_name` | string | e.g. "CS-301" |
| `section` | string | |
| `department_id` | ObjectId | |
| `semester` | int | |
| `teacher_ids` | ObjectId[] | → `users` with role teacher |
| `subject_ids` | ObjectId[] | → `subjects` |
| `academic_year` | string | |
| `status` | enum | |

**Indexes:** unique `{class_name, section, academic_year}`; multikey `teacher_ids`; `department_id`.

### ★ `attendance`
One record per student, subject and day.

| Field | Type | Notes |
|---|---|---|
| `student_id` | ObjectId | |
| `class_id` | ObjectId | |
| `subject_id` | ObjectId | added (design selects a subject) |
| `term_id` | ObjectId | |
| `date` | date | day only |
| `status` | enum | `present` / `absent` / `leave` |
| `recorded_by` | ObjectId | |

**Indexes:** unique `{student_id, subject_id, date}`; `{class_id, subject_id, date}`; `{student_id, term_id}`.  
**Validation:** date not in the future; student belongs to `class_id`; teacher assigned to the class; re-saving a date replaces the record.

### ★ `assignments`
| Field | Type | Notes |
|---|---|---|
| `title`, `description?` | string | |
| `subject_id`, `class_id`, `term_id` | ObjectId | |
| `maximum_marks` | number | > 0 |
| `deadline` | date | |
| `scores` | array | embedded, at most 300 items: `{student_id, marks_obtained, submitted_at?, graded_by, graded_at}` |
| `created_by` | ObjectId | |

**Derived status (not stored):** `active` (deadline in the future), `grading` (deadline passed and some students unscored), `completed` (all students scored). The design's "Upcoming" is dropped.  
**Indexes:** `{class_id, deadline}`; `{subject_id}`; multikey `scores.student_id`.  
**Validation:** `0 ≤ marks_obtained ≤ maximum_marks`; each `student_id` belongs to the class; no duplicate `student_id` in `scores`.

### ★ `academic_records`
One document per student per exam session.

| Field | Type | Notes |
|---|---|---|
| `student_id`, `subject_id`, `class_id` | ObjectId | |
| `semester` | int | |
| `academic_year` | string | |
| `exam_type` | enum | `quiz` / `midterm` / `final` / `previous` |
| `exam_title` | string | e.g. "Midterm: ML Foundations" |
| `exam_date` | date | |
| `exam_group_id` | string | one value shared by all students of the same exam session, created by the server |
| `marks_obtained` | number | 0 ≤ x ≤ `total_marks` |
| `total_marks` | number | > 0 |
| `recorded_by`, `recorded_at` | | |

**Indexes:** unique `{student_id, exam_group_id}`; `{class_id, exam_group_id}`; `{student_id, subject_id, academic_year}`; `{subject_id, academic_year}`.  
**Derived "exam sessions" list:** an aggregation grouped by `exam_group_id` (average, number of students; status `grading` if fewer records than the class roster, `completed` otherwise).

### `student_engagement` (D-03)
| Field | Type | Notes |
|---|---|---|
| `student_id` | ObjectId | |
| `metric` | enum | `study_hours_per_week` / `class_participation` |
| `value` | number | study hours: 0–80, step 0.5. Participation: integer 0–100 |
| `period_start`, `period_end` | date | week (Monday–Sunday) or calendar month |
| `term_id` | ObjectId | |
| `class_id`, `subject_id` | ObjectId? | required for participation, empty for study hours |
| `source` | enum | `student_self_report` / `teacher_observation` / `admin_correction` |
| `recorded_by` | ObjectId | |
| `recorded_at`, `updated_at`, `revision` | | edits increment `revision`; old values go to `audit_logs` |

**Indexes:** unique `{student_id, metric, period_start, class_id, subject_id}`; `{student_id, term_id, metric}`.  
**Validation:** metric and source must agree (study hours only from the student or an admin correction; participation only from an assigned teacher or an admin correction); period aligned to week or month start; not in the future; entry window per Section 4.4.3.

### ★ `predictions`
| Field | Type | Notes |
|---|---|---|
| `student_id`, `term_id` | ObjectId | |
| `prediction_type` | enum | `single` / `batch` |
| `input_features` | object | snapshot of every input used |
| `feature_provenance` | object | per input: `{source, period, records_used}` or `manual_entry` |
| `predicted_marks` | number | 0–100 |
| `predicted_category` | enum | `At Risk` / `Average` / `Good` |
| `class_probabilities` | object | `{"At Risk": p, "Average": p, "Good": p}` |
| `confidence` | number | probability of the predicted category (0–1) |
| `category_thresholds_used` | object | thresholds the classifier was trained with |
| `risk_score` | number | 0–100 (Section 4.2.2) |
| `risk_level` | enum | `High` / `Medium` / `Low` (**separate from the category**) |
| `risk_breakdown` | object | points per component, inputs used, `not_evaluated[]` |
| `risk_policy_version` | int | |
| `explanation` | object | `{method, base_value, contributions[], top_risk_factors[]}` |
| `model_version` | string | matches a folder in `ml/artifacts/` |
| `created_by`, `created_at` | | |

**Indexes:** `{student_id, created_at:-1}`; `{risk_level, created_at:-1}`; `{model_version}`. **Predictions are immutable.**

### ★ `interventions`
`student_id`, `teacher_id`, `prediction_id?`, `description`, `recommended_action`, `follow_up_date?`, `status` (`open` / `in_progress` / `completed` / `cancelled`), `visible_to_student` (bool), `outcome_note?`, `created_at`, `updated_at`.  
Indexes: `{student_id, created_at:-1}`; `{teacher_id, status}`; `{follow_up_date}`.

### `notifications`
`user_id`, `type` (`risk_flag` / `follow_up_due` / `import_done` / `system`), `title`, `message`, `link?`, `is_read`, `created_at`. Index `{user_id, is_read, created_at:-1}`; TTL 180 days. (P2.)

### `audit_logs`
`actor_id`, `action` (e.g. `student.create`, `user.create`, `user.deactivate`, `settings.update`, `engagement.correct`, `import.commit`, `prediction.create`, `login.failed`), `entity`, `entity_id`, `meta`, `ip?`, `created_at`. Indexes `{created_at:-1}`, `{actor_id}`. Passwords and tokens are never stored.

### `system_settings`
A single document:

| Field | Default | Validation |
|---|---|---|
| `category_thresholds` | `{at_risk_below: 50, good_from: 70}` | `0 < at_risk_below < good_from ≤ 100` |
| `attendance` | `{threshold: 75, target: 90}` | 0–100 |
| `risk_policy` | `{version: 1, weights: {model: 50, attendance: 20, trend: 15, assignments: 15}, attendance_gap: 15, declining_drop_points: 10, medium_from: 30, high_from: 60}` | weights sum to 100; `0 < medium_from < high_from ≤ 100` |
| `engagement_rules` | `{study_hours_max: 80, study_hours_step: 0.5, participation_max: 100}` | positive numbers |
| `current_term_id` | — | must exist |

Every change is written to `audit_logs`; `risk_policy.version` increments when the policy changes.

### `revoked_tokens`
`jti` (unique), `user_id`, `expires_at` (TTL index, `expireAfterSeconds: 0`), `revoked_at`, `reason` (`logout` / `admin`).

## 9.2 Referential rules

- MongoDB does not enforce references. Services check that referenced documents exist on create and update.
- Deactivating a student, class, subject or teacher never deletes related records.
- `$lookup` is used only where needed; aggregations begin with `$match` on indexed fields.

## 9.3 Aggregations the dashboards depend on

| Metric | Source |
|---|---|
| Attendance % per student or class | `attendance` grouped by student and status |
| Average marks per student, subject, term | `academic_records`, plus `assignments.scores` for assignment averages |
| Performance distribution and observed category | `$bucket` on per-student average marks, using `category_thresholds` |
| Latest risk per student | latest `predictions` document per student (`$sort` then `$group`) |
| Declining performance | compare average marks of the last two assessment windows |
| Attendance vs performance scatter | per-student attendance % joined with average marks |
| Study hours and participation inputs | `student_engagement` averages for the term (Section 4.4.3) |

---

# 10. API Implementation Plan

**Base path:** `/api/v1`. **Auth:** `Authorization: Bearer <jwt>` except where "Public".  
**Roles:** A = Admin, T = Teacher, S = Student. "T (scoped)" = only classes/students assigned to that teacher. "S (own)" = only the student's own data.  
**Errors:** `{ "error": { "code": "VALIDATION_ERROR", "message": "…", "details": [] } }` with 400/401/403/404/409/422/500.  
**Lists:** `?page=1&page_size=20` → `{ "items": [], "total": 0, "page": 1, "page_size": 20 }`.  
**Origin column:** *PRD* = listed in PRD §10. *Added* = required by a PRD functional requirement or by a design screen, not listed in the PRD.

## 10.1 Authentication

| Method | Path | Purpose | Roles | Request → Response | Origin |
|---|---|---|---|---|---|
| POST | `/auth/register` | Student self-registration (D-01). No `role` field is accepted. | Public | `{student_code, email, password}` → `202 {message}` (same message for every outcome) | PRD |
| POST | `/auth/verify-email` | Activate the account and link it to the student record | Public | `{token}` → `204` | Added (D-01) |
| POST | `/auth/login` | Sign in | Public | `{email, password}` → `{access_token, token_type: "bearer", expires_in, user: {…, must_change_password}}` | PRD |
| POST | `/auth/logout` | Revoke the presented token only | Any | — → `204` (idempotent) | PRD |
| GET | `/auth/me` | Current user | Any | — → `{id, full_name, email, role, student_id?, must_change_password}` | PRD |
| POST | `/auth/forgot-password` | Request reset (always `202`) | Public | `{email}` → `202` | PRD |
| POST | `/auth/reset-password` | Set a new password with a token (also used for first-time setup links) | Public | `{token, new_password}` → `204` | PRD |
| PATCH | `/auth/me` | Update own name and phone | Any | `{full_name?, phone?}` → user | Added (FR-01 profile) |
| POST | `/auth/change-password` | Change own password; invalidates older tokens | Any | `{current_password, new_password}` → `200 {access_token}` | Added (§12.2) |

## 10.2 Users (administration)

| Method | Path | Purpose | Roles | Request → Response | Origin |
|---|---|---|---|---|---|
| POST | `/users` | Create a **teacher** or another **admin** (D-01). Students are never created here; they self-register. | A | `{full_name, email, role: "teacher" \| "admin", teacher_profile?}` → `201 user` (`active`, `must_change_password: true`; setup link emailed, or a one-time temporary password returned once) | Added (§4.1) |
| GET | `/users` | List and filter by role, status, search | A | query → paged users | PRD |
| GET | `/users/{user_id}` | One user | A | → user | PRD |
| PATCH | `/users/{user_id}` | Update profile, role, status; "sign out everywhere" | A | partial user → user | PRD |
| DELETE | `/users/{user_id}` | Deactivate (soft); sets `tokens_valid_after` | A | → `204` | PRD |

## 10.3 Academic structure

All lists are readable by A and T; writes are A only. Added to satisfy §4.1 "manage subjects, departments, semesters, classes".

| Method | Path | Purpose | Roles |
|---|---|---|---|
| GET/POST | `/departments`, PATCH `/departments/{id}` | Departments | read A,T · write A |
| GET/POST | `/subjects`, PATCH `/subjects/{id}` | Subjects | read A,T · write A |
| GET/POST | `/terms`, PATCH `/terms/{id}` | Academic terms; set current | read all · write A |
| GET | `/classes` | List (T scoped) | A, T |
| POST | `/classes` | Create class with teachers/subjects | A |
| GET | `/classes/{class_id}` | Detail + KPIs | A, T (scoped) |
| PATCH | `/classes/{class_id}` | Update, assign teachers/subjects | A |
| GET | `/classes/{class_id}/students` | Roster with attendance % | A, T (scoped) |

Request example (`POST /classes`): `{class_name, section, department_id, semester, academic_year, teacher_ids[], subject_ids[]}` → class.

## 10.4 Students

| Method | Path | Purpose | Roles | Notes | Origin |
|---|---|---|---|---|---|
| POST | `/students` | Create student | A, T | Generates `student_code`. Does **not** create a login; the student links their account by email verification (D-01). | PRD |
| GET | `/students` | List with `search`, `department_id`, `class_id`, `semester`, `status`, `risk`, paging | A, T (scoped) | Row = `{id, student_code, full_name, email, department, class, semester, avg_marks, attendance_pct, performance_status}` | PRD |
| GET | `/students/{student_id}` | Profile + KPIs (attendance, assignment completion, exam average, latest prediction, risk indicators) | A, T (scoped), S (own) | | PRD |
| PATCH | `/students/{student_id}` | Update | A, T (scoped) | | PRD |
| DELETE | `/students/{student_id}` | Deactivate (soft) | A | | PRD |

## 10.5 Attendance

| Method | Path | Purpose | Roles | Request → Response | Origin |
|---|---|---|---|---|---|
| POST | `/attendance` | Save a whole class sheet for one subject/date (upsert) | T (scoped) | `{class_id, subject_id, date, records:[{student_id, status}]}` → `{saved, today_pct}` | PRD |
| GET | `/attendance` | Query by `class_id`, `subject_id`, `date_from`, `date_to` | A, T (scoped) | → paged records | PRD |
| GET | `/attendance/student/{student_id}` | History | A, T (scoped), S (own) | → paged records | PRD |
| GET | `/attendance/summary/{student_id}` | Percentages (overall, per subject, monthly trend) | A, T (scoped), S (own) | → `{overall_pct, held, attended, by_subject[], monthly[]}` | PRD |

## 10.6 Assignments, examinations and engagement

| Method | Path | Purpose | Roles | Origin |
|---|---|---|---|---|
| POST | `/assignments` | Create assignment | T (scoped) | Added (FR-06) |
| GET | `/assignments` | List by class, subject, derived status; includes average score | A, T (scoped) | Added |
| GET | `/assignments/{id}` | Detail with embedded scores | A, T (scoped) | Added |
| PATCH | `/assignments/{id}` | Edit | T (own) | Added |
| PUT | `/assignments/{id}/scores` | Bulk enter or update `{scores:[{student_id, marks_obtained, submitted_at?}]}` | T (scoped) | Added |
| GET | `/assignments/student/{student_id}` | A student's assignments and scores | A, T (scoped), S (own) | Added |
| POST | `/academic-records` | Enter results for one exam session: `{class_id, subject_id, term_id, exam_type, exam_title, exam_date, total_marks, records:[{student_id, marks_obtained}]}` → `{exam_group_id, saved}` | T (scoped) | PRD |
| GET | `/academic-records/exams` | Exam sessions (grouped): class, subject, type, title, date, total marks, students recorded, average, derived status | A, T (scoped) | Added (design Examinations tab) |
| GET | `/academic-records` | Filter by class, subject, term, exam type | A, T (scoped) | PRD |
| GET | `/academic-records/student/{student_id}` | A student's results | A, T (scoped), S (own) | PRD |
| PATCH | `/academic-records/{record_id}` | Correct a mark (audited) | T (scoped), A | PRD |
| PUT | `/engagement/study-hours` | Student reports hours for a week: `{period_start, hours}` (validation in 4.4.3) → record | S (own) | Added (D-03) |
| GET | `/engagement/study-hours/me` | Own weekly history | S | Added |
| GET | `/engagement/study-hours/{student_id}` | A student's weekly history | A, T (scoped) | Added |
| PUT | `/engagement/participation` | Teacher records a month: `{class_id, subject_id, period_start, records:[{student_id, score}]}` | T (scoped) | Added (D-03) |
| GET | `/engagement/participation` | Read by `class_id`, `subject_id`, `period_start` | A, T (scoped) | Added |
| PATCH | `/engagement/{record_id}` | Admin correction outside the entry window (audited, source `admin_correction`) | A | Added |

## 10.7 Machine learning

| Method | Path | Purpose | Roles | Request → Response | Origin |
|---|---|---|---|---|---|
| GET | `/predictions/features/{student_id}?term_id=` | Pre-fill the inputs the active model uses from stored data, including study hours and participation (4.4.3) | A, T (scoped) | → `{features:{…}, missing:[…], provenance:{…}}` | Added (§13.2 step 2) |
| POST | `/predictions/predict` | Predict and store | A, T (scoped) | `{student_id, term_id, features:{attendance_pct, study_hours, previous_exam_marks, assignment_score_pct, quiz_score_pct, participation_score}}` → see below | PRD |
| POST | `/predictions/predict-batch` | Predict for a class/cohort | A, T (scoped) | `{class_id?, term_id}` → `{count, at_risk_count}` | Added (design "Run Prediction") |
| GET | `/predictions` | List/filter (`risk_level`, `class_id`, date range) | A, T (scoped) | → paged | PRD |
| GET | `/predictions/{prediction_id}` | One prediction with explanation | A, T (scoped), S (own) | | PRD |
| GET | `/predictions/student/{student_id}` | History (for trend chart) | A, T (scoped), S (own) | | PRD |
| GET | `/predictions/model-metrics` | Active model, comparison tables, confusion matrix, limitations, thresholds used (read from `metrics.json` and `metadata.json`) | A, T | → metrics document | PRD |

**`POST /predictions/predict` response (shape):**

```json
{
  "id": "…",
  "student_id": "…",
  "predicted_marks": 72.0,
  "predicted_category": "Good",
  "confidence": 0.89,
  "risk_score": 14.0,
  "risk_level": "Low",
  "risk_breakdown": {"model": 1.5, "attendance": 0, "trend": 0, "assignments": 12.5, "not_evaluated": []},
  "risk_policy_version": 1,
  "class_probabilities": {"At Risk": 0.03, "Average": 0.08, "Good": 0.89},
  "explanation": {
    "method": "shap_tree",
    "base_value": 60.1,
    "contributions": [{"feature": "attendance_pct", "value": 88, "impact_points": 8.4}],
    "top_risk_factors": ["Previous exam marks"],
    "note": "Model-based explanation, not proof of cause."
  },
  "model_version": "v1.0.0",
  "created_at": "…"
}
```

The values above only illustrate the response shape (marks and confidence are taken from the design mock-up). They are not results from any trained model. In this example the student is classified "Good" and still has a 14-point risk score because the category and the risk level are computed separately (Section 4.2).

## 10.8 Early warning and interventions

| Method | Path | Purpose | Roles | Origin |
|---|---|---|---|---|
| POST | `/interventions` | Log intervention `{student_id, description, recommended_action, follow_up_date?, prediction_id?}` | T (scoped) | Added (FR-15) |
| GET | `/interventions` | List by status, student, teacher, follow-up due | A, T (own) | Added |
| GET | `/interventions/student/{student_id}` | History | A, T (scoped), S (own, visible only) | Added |
| PATCH | `/interventions/{id}` | Update status/notes/outcome | T (own), A | Added |

## 10.9 Analytics and dashboards

All are role-scoped by the backend. `term_id`, `department_id`, `class_id` are optional filters.

| Method | Path | Purpose | Roles | Response summary | Origin |
|---|---|---|---|---|---|
| GET | `/analytics/overview` | Dashboard KPIs, recent activity, preview lists | A, T, S | Admin: students, teachers, classes, avg attendance, avg performance, at-risk (count, %); Teacher: assigned students/classes, avg class marks, attendance, at-risk; Student: attendance, assignment %, exam average, latest prediction | PRD |
| GET | `/analytics/performance` | Distribution, subject-wise, semester trend, department-wise, assignment vs exam, progress over time | A, T, S (own) | arrays for Recharts | PRD |
| GET | `/analytics/attendance` | Status breakdown, trends, attendance vs performance points | A, T, S (own) | | PRD |
| GET | `/analytics/at-risk-students` | KPI counts + paged table (`risk_level`, `department_id`, `search`) with main risk factors and last prediction date | A, T (scoped) | | PRD |

## 10.10 Import, reports, notifications, settings

| Method | Path | Purpose | Roles | Origin |
|---|---|---|---|---|
| POST | `/import/students?mode=preview` | Upload CSV or XLSX (multipart). Returns columns, suggested mapping, total, valid, error and duplicate counts, row errors, sample rows. Nothing is saved. | A | PRD |
| POST | `/import/students?mode=commit` | Upload the same file with the confirmed `mapping`. The file is validated again and only valid rows are saved. Returns the import summary. | A | PRD |
| POST | `/import/students?mode=errors` | Same upload; returns the error log as CSV | A | Added |
| POST | `/import/academic-records?mode=preview\|commit\|errors` | Same three modes for academic records | A, T (scoped) | PRD |
| GET | `/reports/student/{student_id}?format=pdf\|csv` | Student performance report | A, T (scoped), S (own) | PRD |
| GET | `/reports/class/{class_id}?format=` | Class performance report | A, T (scoped) | PRD |
| GET | `/reports/attendance?class_id=&format=` | Attendance report | A, T (scoped) | Added (FR-13) |
| GET | `/reports/subject/{subject_id}?format=` | Subject performance report | A, T (scoped) | Added |
| GET | `/reports/at-risk?format=` | At-risk report | A, T (scoped) | Added |
| GET | `/reports/predictions?format=` | Prediction report | A, T (scoped) | Added |
| GET | `/notifications` | Own notifications (`unread_only`) | Any | Added (§12.2, P2) |
| PATCH | `/notifications/{id}/read` | Mark read | Any | Added (P2) |
| GET | `/settings` | Read settings (thresholds readable by T and S; full document by A) | A, T, S | Added (§4.1) |
| PATCH | `/settings` | Update category thresholds, attendance thresholds, risk policy, engagement limits (validated as in Section 9.1; audited) | A | Added (D-04) |
| GET | `/audit-logs` | Activity log | A | Added (§4.1) |
| GET | `/health` | Liveness, database and model status | Public | Added (deployment) |

**Not created (out of scope):** online classes, fees, payroll, ERP or student-information-system sync, parent portal, LMS, mobile-specific endpoints, exam scheduling, model training endpoints (training is offline).

---

# 11. Module-Wise Development Phases

Sixteen phases, in the order you specified. Two sequencing notes:

1. **Phases 8–9 (ML) form a parallel track.** They depend only on Phase 1. Start Phase 8 early, because dataset suitability decides the prediction form fields and the risk thresholds. **Gate G-ML (end of Phase 8)** must be passed before Phase 10, and before the prediction form is finalised in Phase 11.
2. **Each feature phase includes its own frontend wiring.** Phase 14 does not "connect everything for the first time". It removes remaining mock data, fixes cross-module gaps and runs full role walk-throughs.

| Phase | Name | Depends on | Track |
|---|---|---|---|
| 1 | Foundation and environment | — | Core |
| 2 | UI design analysis and frontend foundation | 1 | Frontend |
| 3 | Authentication and RBAC | 1, 2 | Core |
| 4 | Database design and academic structure | 1, 3 | Backend |
| 5 | Students, classes, subjects, attendance, assignments, examinations | 3, 4, 2 | Core |
| 6 | Admin, Teacher, Student dashboards | 5 | Core |
| 7 | Academic analytics and visualization | 5, 6 | Core |
| 8 | Dataset, preprocessing, EDA | 1 | ML (parallel) |
| 9 | ML model development and evaluation | 8 | ML (parallel) |
| 10 | ML integration with FastAPI | 5, 9 + Gate G-ML | Core + ML |
| 11 | Explainable AI and prediction history | 10 | Core + ML |
| 12 | Early warning and interventions | 11 | Core |
| 13 | CSV/Excel import and reports | 5, 12 | Core |
| 14 | Frontend–backend integration hardening | 6–13 | Core |
| 15 | Testing, security, QA | 14 | Quality |
| 16 | Deployment and documentation | 15 | Delivery |

**Suggested timeline for a ~16-week FYP** (adjust to your calendar): P1–2 weeks 1–2; P3 week 3; P4–5 weeks 4–6; P8–9 weeks 3–7 in parallel; P6–7 weeks 7–8; P10–11 weeks 9–10; P12–13 weeks 11–12; P14 week 13; P15 weeks 14–15; P16 week 16.

**Execution protocol for Kiro:** one phase per session. Before starting a phase, read `PRD.MD`, this plan's phase section, the listed `design-preference/` screens and their `screen.png`. At the end, run the phase tests, tick the checklist ([Section 19](#19-final-implementation-checklist)) and stop for approval.

**Phase 1 environment gate (D-17):** no other phase starts until the Python environment passes the smoke test in Section 4.4.6. **Gate G-ML (D-15):** no ML integration starts until a dataset has passed the Phase 8 verification and you have approved it.

---

# 12. Detailed Tasks for Each Phase

Abbreviations: **BE** backend, **FE** frontend, **DB** database. Endpoint IDs refer to Section 10.

---

## Phase 1 — Project Foundation and Environment Setup

**Objective:** a clean, reproducible repository where frontend, backend and ML each run, with a **verified Python environment**, configuration and conventions in place.  
**Prerequisites:** your explicit go-ahead for Phase 1; D-17 approved conditionally (Python 3.14 is installed as the first task); a MongoDB Atlas cluster, database user and connection string placed in `backend/.env` by you (needed for the database connectivity task only); a GitHub remote (needed only for pushing). D-02 (email provider) is **not** needed in this phase.

**Tasks**
- Root: add `.gitignore`, `README.md`; commit existing `PRD.MD`, `design-preference/`, `frontend/`, `docs/`, `ml/` in separate commits (design reference committed as-is).
- **Environment gate (D-17), in this order:**
  1. Install Python 3.14 (conditionally approved, D-17) beside the existing interpreters. The current 3.15.2 venv is left untouched.
  2. Create a new virtual environment with 3.14 and install pinned versions of the stack (FastAPI, Pydantic, PyMongo, NumPy, SciPy, Pandas, scikit-learn, SHAP, Joblib, bcrypt or Argon2, PyJWT).
  3. Write and run `backend/scripts/check_env.py`: import every package; fit, save and reload a small scikit-learn `Pipeline`; run a SHAP `TreeExplainer` on a tiny tree model; make one request through the FastAPI test client; construct a PyMongo `AsyncMongoClient`; hash and verify a password.
  4. Record versions and results in `docs/testing/environment_check.md`.
  5. **If it passes:** continue on 3.14. **If Smart App Control blocks any package:** stop and choose among WSL2 or Docker for backend and ML, a cloud notebook plus Linux container, or changing the Windows setting yourself (options and trade-offs in 4.4.6).
- BE: `requirements.txt` and `requirements-dev.txt` with pinned versions; resolve the conflicts in Section 4.5 (PyMongo Async instead of Motor; PyJWT; direct bcrypt or Argon2).
- BE: scaffold `app/` (`main.py`, `core/config.py` with pydantic-settings, `core/errors.py`, `core/logging.py`), `GET /health`, CORS, settings from `.env`.
- DB: create the Atlas cluster and database user; allow-list IP; store the URI only in `.env` (git-ignored); commit `.env.example`.
- BE: `db/client.py` with `AsyncMongoClient` created in the FastAPI lifespan and closed on shutdown; connectivity check in `/health`.
- Email (D-02, provider pending): add `utils/emailer.py` with a pluggable backend chosen by `EMAIL_BACKEND` (`log` or `smtp`). Only `log` is used until a provider is chosen. No provider-specific code is written.
- FE: keep the Vite template for now; add `.env.example` (`VITE_API_BASE_URL`); check lint config; run `npm run build` once and record whether Smart App Control or Node 26 causes any problem.
- ML: create `ml/` folders (`data`, `notebooks`, `src`, `artifacts`, `reports`) and `ml/requirements.txt`.
- Git: branch strategy (`main`, `develop`, `feature/phase-N-*`), commit message convention, GitHub repository.

**Files created:** `.gitignore`, `README.md`, `backend/requirements*.txt`, `backend/.env.example`, `backend/app/{main.py,core/*,db/client.py,utils/emailer.py}`, `backend/scripts/check_env.py`, `backend/pytest.ini`, `ml/README.md`, `docs/testing/environment_check.md`, `frontend/.env.example`.  
**Files modified:** none of the PRD or design files.  
**API:** `GET /health`.  
**UI screens:** none.  
**Testing:** `check_env.py` passes; `GET /health` returns 200 with DB status; the app refuses to start with a missing required environment variable; no secrets in Git (`git ls-files` shows no `.env`).  
**Deliverables:** passing environment check, running empty FastAPI app, Atlas connection, repository structure, README with run commands.  
**Done when:** the environment gate passed (or you chose a fallback), `/health` shows the database as reachable, `npm run dev` and `npm run build` succeed, and `.env` is ignored by Git.

---

## Phase 2 — UI Design Analysis and Frontend Foundation

**Objective:** a working React shell and component library that reproduces the Stitch design system, so later phases only compose pages.  
**Prerequisites:** Phase 1.  
**Design inputs:** all 12 `screen.png` / `code.html` files, `DESIGN.md`.

**Tasks (FE)**
1. Install Tailwind (with its Vite plugin) and remove unused template files (`App.css`, `hero.png`, `react.svg`, `vite.svg`, template styles).
2. Create the Tailwind theme from `DESIGN.md` tokens: colours (full Material-style set used in the HTML configs), Inter font, type scale (`headline-*`, `title-*`, `body-*`, `label-*`), radii (8 / 12 / pill), spacing, shadows. Add `.tabular-nums` globally on numeric components. Install Inter via a package (no CDN).
3. Replace Material Symbols with Lucide icons through one `lib/icons.js` map. Examples (verify exact export names in the installed Lucide version): dashboard→`LayoutDashboard`, school→`GraduationCap`, class→`BookOpen`, fact_check→`ClipboardCheck`, assignment→`ClipboardList`, quiz→`FileQuestion`, analytics→`BarChart3`, psychology→`Brain`, warning→`TriangleAlert`, assessment→`FileBarChart`, settings→`Settings`, notifications→`Bell`, help→`CircleHelp`, search→`Search`, download→`Download`, add→`Plus`, upload→`CloudUpload`, check_circle→`CircleCheck`, trending_down→`TrendingDown`.
4. Build UI primitives: Button (primary/secondary/ghost), Input, Select, Textarea, Checkbox, Radio, Slider, Toggle, Badge/Chip (success/warning/danger/neutral), Card, KpiCard, Tabs, Modal, Toast, DataTable (sticky header, row hover, pagination), Pagination, EmptyState, Skeleton, ProgressBar, Tooltip.
5. Build layout: `AppShell` with collapsible sidebar (240/64 px, mobile drawer), `Topbar` (search, bell, help, user menu), `Breadcrumbs`, `PageHeader`.
6. Build Recharts wrappers styled to the design: bar (single, grouped, horizontal), line/area with dots, scatter, donut/ring score, dashed light gridlines, white tooltip card.
7. Router skeleton with `ProtectedRoute`/`RoleRoute` (stub auth), nav config per role (Section 8.3), 404 page.
8. Build **static, mock-data** versions of the auth screens only (login/register tabs, forgot password, reset password) to validate the system. Design the missing forgot/reset screens from existing components (A-03).
9. Create a `docs/ui-notes.md` listing design-to-component mapping and the design decisions D-10…D-14 that were applied.

**Files:** `frontend/vite.config.js`, `src/index.css`, `src/app/*`, `src/components/{ui,charts,layout}/*`, `src/lib/{icons,constants}.js`, `src/features/auth/*`.  
**Files removed:** only template assets inside `frontend/`.  
**API:** none.  
**UI screens:** Login/Register, Forgot Password, Reset Password, Not Found, shell for all others.  
**Testing:** Vitest + RTL for Button, Badge, DataTable, Tabs, KpiCard rendering; visual comparison of login screen with `edu.ai_login_registration/screen.png` at 1280 px and 375 px; keyboard focus rings visible; contrast check on primary button and badges.  
**Deliverables:** component library, shell, auth UI.  
**Done when:** shell renders for all three role navs; login/register match the screenshot within normal tolerance; no CDN or external font requests in the network tab; `npm run build` passes.

---

## Phase 3 — Authentication and Role-Based Access Control

**Objective:** secure login, the approved registration policy (D-01), logout with real revocation, password reset and enforced role permissions.  
**Prerequisites:** Phases 1–2. Built and tested with the `log` email backend. The D-02 provider must be chosen before end-to-end testing with real mailboxes.

**BE tasks**
- `users` and `revoked_tokens` collections and indexes (reset and verification tokens are embedded in `users`).
- `core/security.py`: hash and verify (bcrypt cost 12+ or Argon2id), JWT create and decode with HS256 pinned, `jti`, `iat`, `exp`, `iss`, `aud`; token generators using `secrets.token_urlsafe`, stored as SHA-256 hashes, compared with `hmac.compare_digest`; password policy.
- `core/deps.py`: `get_current_user` implementing the six-step validation order in Section 6.5 (including **fail closed** with 503 if the revocation lookup fails, role read from the database, `iat` vs `tokens_valid_after`), and `require_roles(*roles)`.
- Services and routers for all endpoints in 10.1 and 10.2.
- **Student registration (D-01):** match `student_code` **and** lower-cased `email` to exactly one active, unlinked student; identical generic response for every outcome; create `pending_verification` user; send a verification link to the **registered** email; `verify-email` activates and links `students.user_id` atomically; rate limits per IP and per `student_code`; re-registration while pending re-sends the link.
- **No public admin or teacher registration:** `/auth/register` rejects any `role` field. `POST /users` (Admin) creates teachers and admins with `must_change_password` and a one-time setup link or temporary password. `scripts/create_admin.py` creates the first admin.
- Logout: revoke only the presented token's `jti` (upsert, idempotent). Password change, reset, role change and deactivation set `tokens_valid_after`.
- Forgot and reset password: generic 202, single-use hashed token, 30-minute expiry.
- Login throttle (5 failures per 15 minutes) and audit entries for failures and for account changes.
- Optional fallback for email problems: an Admin can activate a pending student account after checking identity offline (audited); this performs the same atomic link.

**FE tasks**
- `AuthContext` (user, token, login, logout), Axios interceptors (401 clears the session and redirects), route guards, redirect by role, first-login forced password change.
- Login (with "Remember me": `sessionStorage` by default, `localStorage` when ticked), **Register (Student ID, registered email, password, confirm; role selector removed)**, "Check your email" and Verify-email result pages, Forgot, Reset, Profile Settings, Change Password.
- Session-expired and 403 pages.

**DB tasks:** unique `email`, sparse unique token-hash indexes, TTL index on `revoked_tokens.expires_at`.  
**Files:** `backend/app/{core/security.py,core/deps.py,routers/auth.py,routers/users.py,services/auth_service.py,repositories/users_repo.py,schemas/auth.py,schemas/user.py}`, `backend/scripts/create_admin.py`, `frontend/src/{features/auth/*,api/auth.js,hooks/useAuth.js}`.  
**Screens:** Login, Register, Verify email, Forgot, Reset, Profile Settings, Change Password.  
**Testing:** the Auth and Registration rows in Section 14.2: hashing and JWT unit tests; revoked token rejected immediately; logout twice returns 204; token from before a password change, role change or deactivation rejected; `alg: none` or the wrong algorithm, wrong `iss`/`aud` rejected; revocation lookup failure returns 503; a user cannot revoke another's token; RBAC matrix (every endpoint × role); registration succeeds only for a matching, unlinked record and every failure returns the same body; `role` in the register body rejected; teacher accounts only via admin; passwords and token hashes never in responses.  
**Deliverables:** working authentication end to end and a seeded first admin.  
**Done when:** a student can register, verify and sign in; an admin can create a teacher who must change the password at first login; each role sees only its own navigation; direct API calls with the wrong role return 403; PRD acceptance criteria 1 and 2 pass.

---

## Phase 4 — Database Design and Academic Management

**Objective:** implement the schema from Section 9 and the admin-managed academic structure.  
**Prerequisites:** Phase 3.

**BE/DB tasks**
- Create repositories and Pydantic schemas for `departments`, `subjects`, `academic_terms`, `classes`, `system_settings`, `audit_logs`.
- `db/indexes.py` + `scripts/create_indexes.py` creating **all** indexes from Section 9 (idempotent), and optional `$jsonSchema` validators.
- `scripts/seed_demo_data.py`: synthetic demo institution (clearly flagged `demo=true`): departments, subjects, terms, classes, teachers, students, attendance and marks. Used for development, demos and screenshots only, never for model training.
- Endpoints in 10.3 and `/settings`, `/audit-logs`.
- Generic audit logging helper.
- `system_settings` defaults and validation (Section 9.1): category thresholds 50 / 70, attendance 75 / 90, risk policy version 1, engagement limits. Updates are audited, and the response warns when thresholds differ from the active model's training thresholds.

**FE tasks:** Admin pages: Departments, Subjects, Academic Terms, Classes (list, create/edit modal, assign teachers and subjects), User Management and Teacher Management (reuse DataTable, Modal), Settings (category thresholds, attendance thresholds, risk policy, with the model-threshold mismatch warning). These screens are **not designed** in Stitch; build them from existing components and record them as design additions.

**Files:** `backend/app/{repositories,services,routers,schemas}/{departments,subjects,terms,classes,settings,audit}.py`, `backend/scripts/*`, `frontend/src/features/{classes,users,settings}/*`.  
**Testing:** index existence test; uniqueness violations return 409; validation (e.g. two current terms rejected); teachers can read but not write structure; seed script is idempotent.  
**Deliverables:** complete schema, indexes, seed data, admin structure screens.  
**Done when:** Admin can create a department, subject, term, class and assign a teacher; all indexes exist; seed produces a usable demo dataset.

---

## Phase 5 — Student, Class, Subject, Attendance, Assignment and Examination Modules

**Objective:** the day-to-day academic record workflows (FR-03, 04, 05, 06) plus the study-hours and participation workflows (D-03).  
**Prerequisites:** Phases 3–4.  
**Design inputs:** `edu.ai_student_directory`, `edu.ai_student_profile`, `edu.ai_attendance_management`, `edu.ai_assignments_examinations`.

**BE tasks**
- Students CRUD with search, filters and pagination; `student_code` generator; soft deactivate. A student's login is **not** created here (students link through D-01 email verification).
- Teacher-scope helper (class membership) reused by all services.
- Attendance: bulk save (upsert), summaries, history, percentage `Present / (Present + Absent + Leave)`, low-attendance flag from settings.
- Assignments: create and edit; bulk scores into the embedded `scores[]` (max 300, bounds and membership validation); derived status; on-time counts from `submitted_at`.
- Exam sessions and academic records: `POST /academic-records` creates the shared `exam_group_id`; marks validation; `GET /academic-records/exams` aggregation; corrections audited.
- **Engagement (D-03):** `PUT /engagement/study-hours` (student, own record), `PUT /engagement/participation` (assigned teacher), reads, admin correction. Enforce the rules in 4.4.3: ranges, step, period alignment, entry window, one record per period, source and period stored, edits increment `revision` with the old value in `audit_logs`. Provide a `get_engagement_features(student_id, term_id)` function (averages plus provenance) for Phase 10.
- Directory row fields: average marks, attendance %, observed performance status from `category_thresholds`.

**FE tasks**
- **Student Directory:** as designed, plus status filter and Deactivate; Add/Edit Student modal (new); URL-based filters and pagination.
- **Student Profile:** header, KPI cards, performance trend, risk indicators; Attendance, Assignments and Examinations tabs; the ML Prediction and Interventions tabs are placeholders until Phases 11–12. CGPA, rank and LMS items removed (D-06 proposed, K-02).
- **Attendance:** as designed (class, subject, date, Mark All Present, Present/Absent/Leave, live percentage, low-attendance card, 30-day trend, Save toast). Future dates blocked.
- **Assignments & Examinations:** Assignments tab with Create/Edit modal (new). Examinations tab shows exam sessions with an **Add Examination Results** flow (class, subject, type, title, date, total marks, then a numeric marks grid). The "Scheduled/Upcoming" statuses are not built. Marks are numeric, with a derived grade badge.
- **Student role:** read-only Attendance, Assignments, Examinations scoped to self, plus a **Log study hours** card on the dashboard (week selector, 0–80 input in 0.5 steps, "please confirm" above 60, weekly history, clear messages for rejected values).
- **Teacher role:** **Participation grid** (class, subject, month, student rows with 0–100 inputs, rubric hint, Save).

**Files:** `backend/app/{routers,services,repositories,schemas}/{students,attendance,assignments,academic_records,engagement}.py`; `frontend/src/features/{students,attendance,assessments,engagement}/*`.  
**API:** 10.4, 10.5, 10.6.  
**Testing:** attendance % unit tests (all present, mixed, leave, zero classes); duplicate attendance upsert; marks bounds; embedded score validation; engagement tests from the Engagement row in 14.2 (ranges, steps, windows, ownership, source rules, uniqueness, audit of edits); scope tests (teacher A cannot read teacher B's class); pagination boundaries.  
**Deliverables:** working record management and engagement capture for the three roles.  
**Done when:** PRD acceptance criteria 4–7 pass; attendance percentages match hand-calculated cases; a student can report weekly study hours and a teacher can record participation, each stored with period and source.

---

## Phase 6 — Admin, Teacher and Student Dashboards

**Objective:** the three role dashboards (FR-02) from real data.  
**Prerequisites:** Phase 5.  
**Design inputs:** `edu.ai_administrator_dashboard`, `edu.ai_teacher_dashboard`, `edu.ai_student_dashboard`.

**BE tasks:** `GET /analytics/overview` for each role with the KPI set in Section 10.9; recent-activity feed from `audit_logs`; at-risk preview (interim "needs attention" list: attendance below the threshold or observed average marks in the At Risk band. It is **not** a risk level; risk levels appear once predictions exist in Phase 10 and the lists are rebuilt in Phase 12); department-wise performance; student:teacher ratio.

**FE tasks:** build the three dashboards with Recharts: distribution bar, semester trend area/line, attendance breakdown (**Present/Absent/Leave**, not Late/Excused), department-wise bars with target line, teacher trend charts, student progress chart, results table, teacher recommendations. Add a student **subject-wise** chart (B-03). Loading skeletons and empty states.

**Files:** `backend/app/{routers,services}/analytics_overview.py` (or `analytics.py`), `frontend/src/features/dashboard/*`.  
**Testing:** KPI values equal hand-computed values on a fixed fixture; teacher dashboard excludes other teachers' classes; student dashboard returns only self; no hard-coded numbers remain in components.  
**Deliverables:** three working dashboards.  
**Done when:** each dashboard matches its screenshot's layout and all numbers come from the API (acceptance criteria 3, 5 partly).

---

## Phase 7 — Academic Analytics and Data Visualization

**Objective:** the analytics page and shared chart endpoints (FR-12).  
**Prerequisites:** Phases 5–6.  
**Design input:** `edu.ai_academic_analytics`.

**BE tasks:** `GET /analytics/performance`, `GET /analytics/attendance` with filters `term_id`, `department_id`, `class_id`; distribution buckets; subject-wise current vs prior term; attendance-vs-performance points (per student, optionally per cohort); assignment-vs-exam weekly progression; semester trends (mean score, pass rate, at-risk rate); at-risk distribution; cap result sizes for scatter. Add indexes or `$match` ordering revealed by `explain()` on seeded data.

**FE tasks:** analytics page with filters and the five designed charts plus at-risk distribution and exam performance; tooltips; correlation (r) computed server-side and displayed only when sample size is sufficient; Export Report button calls `/reports/...` (wired fully in Phase 13); student version = "my progress".

**Testing:** aggregation correctness on fixtures; empty-data responses return empty arrays not errors; response time check on seeded data of at least 2,000 students (record the number, no assumed target beyond "dashboards render in a few seconds" for NFR-02).  
**Deliverables:** analytics page and endpoints.  
**Done when:** acceptance criterion 13 (interactive charts) passes for Admin and Teacher; filters change charts correctly.

---

## Phase 8 — Dataset Collection, Preprocessing and Exploratory Data Analysis *(parallel track)*

**Objective:** a **verified** dataset (or an agreed stop), a cleaned copy, and a frozen **feature contract**. **D-15 is decided here and nowhere earlier.**  
**Prerequisites:** Phase 1 only.

**Tasks** (method in Section 13)
1. **Shortlist** 2–3 candidate datasets from public repositories, or institutional data if the institution can provide it with written permission. Record the source URL, citation and licence for each. No candidate is preferred in advance.
2. **Verify each candidate** with the checklist in Section 4.4.5 and write the **Dataset Evaluation Report** (`docs/ml/dataset_evaluation.md`): feature availability (PRD feature → column, unit, meaning, or "absent"), target variable and scale, record counts before and after cleaning, missing values per column, quality findings, licence and source, suitability for regression and for the three-class classification at thresholds 50 / 70, leakage risk, population fit. Every claim carries evidence (counts, tables, plots).
3. **Do not fabricate or assume.** Missing features stay missing. A column whose meaning differs from the PRD feature is recorded as a mismatch.
4. Present the report and a recommendation. **Gate G-ML:** you approve the dataset and the final feature list (or tell me to look further).
5. After approval: write `docs/ml/dataset_card.md`; clean (types, ranges, duplicates, missing values); EDA notebook (distributions, correlations, class balance, outliers, leakage review, subgroup balance for the bias note); define the regression target and classification labels with the approved thresholds; create train / validation / test splits with a fixed seed.
6. Write `feature_schema.json` (names, units, ranges, order, application source of each feature). The prediction form is generated from it.

**Files:** `ml/src/{config,load_data,clean,features,split}.py`, `ml/notebooks/01_eda.ipynb`, `docs/ml/dataset_evaluation.md`, `docs/ml/dataset_card.md`, `ml/artifacts/feature_schema.draft.json`.  
**Testing:** pytest checks on `clean.py` (ranges, no duplicates, no NaN after imputation), split sizes and stratification, target not in features, thresholds applied at the correct boundaries (49.99, 50, 69.99, 70).  
**Deliverables:** Dataset Evaluation Report, dataset card, EDA report, processed splits, feature contract.  
**Done when:** the gate is passed with your explicit approval of the dataset. If no candidate passes, the phase ends with a documented stop and your decision on how to proceed.

---

## Phase 9 — Machine Learning Model Development and Evaluation *(parallel track)*

**Objective:** trained, compared, selected, saved models with honest metrics.  
**Prerequisites:** Phase 8.

**Tasks**
- Baselines (mean predictor; majority class).
- Regression: Linear, Decision Tree, Random Forest, Gradient Boosting. Classification: Logistic, Decision Tree, Random Forest, Gradient Boosting.
- Preprocessing inside scikit-learn `Pipeline`/`ColumnTransformer` (imputer, scaler where needed).
- Cross-validation on the training set; hyperparameter search (grid or randomized) on training folds only; validation set for model choice; test set evaluated **once** at the end.
- Metrics: MAE, MSE, RMSE, R²; accuracy, per-class precision, recall, F1, macro averages, confusion matrix.
- Select final models by the criteria in Section 13.8; document trade-offs.
- Export artifacts to `ml/artifacts/v1.0.0/` with metadata and metrics.
- Model card `docs/ml/model_card.md`: intended use, data, metrics, limitations, bias notes.

**Files:** `ml/src/{train_regression,train_classification,evaluate,export_artifacts}.py`, `ml/notebooks/02_experiments.ipynb`, `ml/reports/*`, `ml/artifacts/v1.0.0/*`.  
**Testing:** reloaded artifact reproduces the same predictions on a saved sample; no feature equals target; comparison table generated for all 8 models; seeds fixed.  
**Deliverables:** artifacts, comparison tables, confusion matrices, model card.  
**Done when:** acceptance criterion 9 passes (at least two algorithms compared per task; this plan compares four), and the metrics file is generated by code, not typed by hand.

---

## Phase 10 — ML Model Integration with FastAPI

**Objective:** prediction and risk scoring available through the API using the real artifacts.  
**Prerequisites:** Phases 5 and 9, Gate G-ML.

**BE tasks**
- `app/ml/model_loader.py`: load at startup from `MODEL_ARTIFACT_DIR`; if loading fails, `/health` reports `model: not_loaded` and prediction endpoints return 503. Read `metadata.json` and `metrics.json` for `/predictions/model-metrics` (no database collection).
- `app/ml/features.py`: validate input against `feature_schema.json` (names, ranges, order).
- `app/ml/inference.py`: regression and classification, class probabilities.
- **Risk scoring service** implementing the policy in Section 4.2.2 with values read from `system_settings.risk_policy`: model outlook, attendance, trend and assignment completion from stored records; returns score, level, breakdown, `not_evaluated`, policy version. The floor rule is applied.
- Run CPU-bound inference through `run_in_threadpool` so other requests are not blocked.
- Endpoints `/predictions/features/{id}` (uses `get_engagement_features` from Phase 5, returns provenance), `/predictions/predict`, `/predictions/model-metrics`. Store predictions with snapshot, provenance, risk fields and `model_version`; return `category_thresholds_used` and a warning when it differs from current settings.
- Missing required features return 422 with the field names.

**FE tasks:** ML Predictions page per design, **schema-driven** (only the inputs the active model uses): student and term selectors, pre-filled editable inputs with a small source label (for example "reported by student, last 4 weeks"), attendance slider, Generate Prediction, ring score, **Predicted Category and Academic Risk Level shown as two separate results**, confidence, model version badge, persistent limitations notice. Manually typed values are marked as manual in the result.

**Files:** `backend/app/ml/*`, `backend/app/{routers,services,repositories,schemas}/predictions.py`, `backend/app/services/risk_service.py`, `frontend/src/features/predictions/*`.  
**Testing:** inference unit tests on a saved sample; out-of-range input → 422; missing artifact → 503 with a clear message; risk score equals the four hand-calculated examples in 4.2.2 and the floor rule; category and risk level can differ; settings change does not alter stored predictions; API test posts a prediction and reads it back; concurrency test (two simultaneous requests while one is slow).  
**Deliverables:** working prediction screen backed by real artifacts.  
**Done when:** acceptance criteria 10 and 11 pass; each prediction stores snapshot, provenance, category, risk fields and model version.

---

## Phase 11 — Explainable AI and Prediction History

**Objective:** explanations, history and model-performance views (FR-08, 09, 14).  
**Prerequisites:** Phase 10.

**ML/BE tasks:** `app/ml/explain.py`: SHAP values for the chosen tree model (or fallback in Section 13.9), expressed in marks points; top positive/negative factors; `top_risk_factors` text from negative contributions; global feature importance saved in artifacts. History endpoints (`/predictions`, `/predictions/{id}`, `/predictions/student/{id}`). `/predictions/model-metrics` returns comparison tables and confusion matrix.

**FE tasks:** "Why this prediction?" contribution bars (positive indigo, negative red) with the "not causal" notice; prediction history list and change-over-time chart in the Student Profile **ML Prediction** tab and student **My Predictions**; **Model Performance** panel (new design): comparison tables, selected model, confusion matrix, limitations, dataset note.

**Testing:** contributions plus base value reconstruct the predicted marks (within tolerance) for SHAP; explanation present for every stored prediction; history ordering; student cannot read another student's predictions.  
**Deliverables:** explanation panel, history, model metrics view.  
**Done when:** acceptance criterion 12 passes; limitations are visible to users (§11.5).

---

## Phase 12 — Early Warning and Intervention Management

**Objective:** at-risk monitoring and the intervention workflow (FR-10, 15).  
**Prerequisites:** Phase 11.  
**Design input:** `edu.ai_at_risk_students_dashboard`, profile "Interventions".

**BE tasks:** `GET /analytics/at-risk-students` from the latest prediction per student, filtered by **risk level** (High, Medium, Low); `POST /predictions/predict-batch`; declining-performance rule (D-08, configurable value); notification on a new High risk; intervention endpoints (10.8); follow-up due notifications (computed on read or by a simple scheduled check); outcome tracking (scores before and after `created_at`).  
**Risk policy calibration:** run batch predictions on the available data, plot the distribution of risk scores and the share in each level, and report it to you. If almost everyone or almost no one is High, propose changed defaults (weights, cut-offs). Changes are applied through `PATCH /settings` after your approval, which increments the policy version.

**FE tasks:** At-Risk dashboard (KPIs, tabs All / High / Medium / Low by risk level, department filter, search, table showing the risk level, predicted category and main risk factors, Export CSV, Run Prediction with progress); Log Intervention modal (description, recommended action, follow-up date, status); Interventions page (list, filters, status chips); intervention timeline in Student Profile; student view of visible recommendations; notifications bell and page (P2).

**Testing:** batch prediction on a class; a High-risk student appears in the list and creates a notification; a "Good" student with low attendance can appear as Medium; filter by level returns the right subset; intervention status transitions; student sees only `visible_to_student` items; scope tests.  
**Deliverables:** early warning flow end to end and a short calibration note.  
**Done when:** acceptance criterion 14 and the workflow in PRD §13.3 pass.

---

## Phase 13 — CSV/Excel Import and Report Generation

**Objective:** bulk import with validation and exportable reports (FR-11, 13).  
**Prerequisites:** Phases 5, 12.  
**Design input:** `edu.ai_bulk_import_reports_settings`.

**BE tasks:** parse CSV and XLSX (25 MB limit, extension and content checks, no formulas executed, `openpyxl` read-only); column auto-mapping; per-row validation (required columns, types, ranges, email format, referenced department and class exist); duplicate detection (inside the file and against the database); **stateless flow** on the PRD's endpoints: `mode=preview` returns mapping, counts and errors and saves nothing; `mode=commit` takes the same file and the confirmed mapping, validates again and saves only valid rows; `mode=errors` returns the error log CSV. The import summary is written to `audit_logs`. Report generators (CSV through the standard library, PDF through ReportLab) for the six report types; CSV cells beginning with `= + - @` are neutralised.

**FE tasks:** Bulk Import wizard (target toggle, drag-and-drop, preview with mapping and validation chips, summary of total, valid, errors and duplicates, Confirm Import, Download error log); **Reports** page (new design): report type, scope (class, student, subject), format, Download; Quick Reports; wire the Export buttons on analytics and at-risk pages.

**Testing:** malformed CSV, wrong extension, oversized file, missing columns, duplicate rows, valid file; committing the same file twice creates no duplicates; commit re-validates even if the client skips preview; report content matches database figures; PDF opens; a student cannot access others' reports.  
**Deliverables:** import and reports working.  
**Done when:** acceptance criteria 8 and 15 pass.

---

## Phase 14 — Frontend–Backend Integration Hardening

**Objective:** no mock data left; consistent behaviour across modules.  
**Prerequisites:** Phases 6–13.

**Tasks:** audit every page for hard-coded data; consistent loading/empty/error states; toast messages; form validation messages from API errors; global search (students and classes, **[K-06]**); notifications page; responsive checks at 1440/1024/768/375; Admin Activity Log page; remove "Sample/Demo Data" banners unless `DEMO_MODE=true`; navigation by role per Section 8.3; accessibility pass (labels, focus, contrast, keyboard); CORS and base-URL configuration via env.

**Testing:** scripted walk-through for each role covering every nav item; broken-link check; console free of errors; network tab shows no calls to CDN.  
**Deliverables:** integrated application.  
**Done when:** each role can complete its full workflow in a browser using only real API data.

---

## Phase 15 — Testing, Security and Quality Assurance

**Objective:** evidence that the system works and is secure.  
**Prerequisites:** Phase 14.

**Tasks:** complete the plan in Section 14; fix defects; security review (OWASP-style checklist: auth, access control, injection, file upload, CORS, headers, secrets, dependency audit with `pip-audit`/`npm audit`); performance check with ≥2,000 seeded students; record results in `docs/testing/`; UAT with 2–3 volunteer users per role using a script.  
**Deliverables:** test report, defect log, coverage report, UAT sign-off sheet.  
**Done when:** all P0/P1 defects closed; RBAC matrix 100 % passing; coverage targets in Section 14 met.

---

## Phase 16 — Deployment and Documentation

**Objective:** a deployed, documented system.  
**Prerequisites:** Phase 15.

**Tasks:** production configuration; deploy backend, frontend, Atlas; HTTPS and CORS; environment variables; logging; scheduled database export; smoke tests; write `README.md`, `docs/user-guide/*`, `docs/api/*`, `docs/ml/*`; final report material (architecture, screenshots, metrics, limitations, future work); demo script and demo data.  
**Deliverables:** public URLs, documentation set, demo video script.  
**Done when:** acceptance criterion 16 passes (accessible via browser) and the Definition of Done in Section 18 is satisfied.

---

# 13. Machine Learning Implementation Strategy

Machine learning is a core deliverable. No accuracy or error figure is assumed anywhere in this plan; every number comes from running the code in Phase 9.

## 13.1 Dataset identification and dependency (D-15, pending until Phase 8)

**Dataset availability and quality is the main ML dependency.** No dataset is selected, preferred or assumed. The six inputs in the design (attendance, study hours, previous exam marks, assignment scores, quiz scores, class participation) may not all exist in any one dataset. The selection process:

1. Shortlist 2–3 candidates (public repositories such as UCI or Kaggle, or institutional data with permission). Record source, licence and citation.
2. Run the verification checklist in Section 4.4.5 on each: feature availability, target variable, record count, missing values, quality, licensing and source, suitability for regression and classification. Write the Dataset Evaluation Report.
3. Build a **feature-coverage table** (PRD feature → dataset column, unit and meaning, or "absent").
4. Present the evidence and a recommendation at **Gate G-ML**. You decide.

**Allowed outcomes**
- **A.** Train on the real columns that exist. The model's inputs are exactly those columns; the prediction form is generated from `feature_schema.json`. PRD features the dataset lacks are documented as limitations, not filled in.
- **B.** Add engineered features that are computed from real columns **and** can be computed from data the application stores.
- **Not allowed:** inventing, simulating or randomly generating missing columns (the revision 1 "synthetic columns" option is removed).
- **If no candidate passes:** stop and decide together (another dataset, a reduced feature set, or collecting institutional data).

**Definition alignment.** The meaning and unit of "study time" and "participation" in the dataset must match how the application records them (D-03: hours per week, and a 0–100 teacher score). If they differ, the feature is excluded or the mismatch is documented as a limitation.

**Separation.** The application's seed data (Phase 4) is synthetic and is never used to train a model or to report metrics.

## 13.2 Target variables

| Task | Target | Definition |
|---|---|---|
| Regression | Expected examination marks | Final/end-term score on a 0–100 scale (rescale if the dataset uses another scale; record the rule). |
| Classification | Performance category | `At Risk` / `Average` / `Good` from marks thresholds **50 and 70 (approved D-04)**. The thresholds used are saved in `metadata.json`. The dataset's own pass/fail grading is not substituted. |

Because the category is derived from the same marks, train the classifier on the same features as the regressor, **never** on the regression target or anything computed from it.

## 13.3 Feature selection and contract

- Start with the PRD's six features, adjusted to the dataset (13.1).
- Remove: identifiers, free text, and any column recorded after the outcome (e.g. a final grade column when predicting the final grade).
- Write `feature_schema.json`: ordered feature names, units, allowed min/max, whether missing is allowed, and the application source of each feature (e.g. "attendance → `attendance` aggregate"). The backend validates inputs against this file.
- Use only features the application can compute at prediction time.

## 13.4 Data cleaning and missing values

- Normalise types and units; clip or reject impossible values (e.g. attendance outside 0–100).
- Remove exact duplicate rows; document how many.
- Missing values: numeric → median imputation inside the pipeline (fitted on training data only); categorical → most frequent or "Unknown". Rows with a missing target are dropped. Report the share of missing values per column.
- Encode categorical features (one-hot) inside the `ColumnTransformer`.
- At inference, a missing required value returns a 422; the form shows which fields to fill (no silent imputation of user input).

## 13.5 Exploratory data analysis

Notebook `01_eda.ipynb`: target distribution; class balance; feature distributions and outliers; correlation matrix; feature-vs-target plots; check for near-constant features; check for leakage candidates; check for subgroup imbalance (e.g. gender if present) for the bias note. Figures saved to `ml/reports/`.

## 13.6 Feature engineering

Keep minimal and reproducible in the live system: percentage normalisation of scores to 0–100; optional ratios (e.g. assignment average / previous marks). Every engineered feature must have a documented computation from stored application data.

## 13.7 Splitting and leakage prevention

| Control | Rule |
|---|---|
| Split | 70 / 15 / 15 train / validation / test; stratified by category; fixed seed; saved to files. |
| Groups | If the dataset has multiple rows per student, split by student (`GroupShuffleSplit`) so one student is never in two sets. |
| Fit scope | Imputers, scalers and encoders are fitted inside the `Pipeline` on training folds only. |
| Target leakage | No target-derived or post-outcome column; a test asserts target ∉ features. |
| Test set | Used once, after model and hyperparameters are frozen. |
| Time | If the data has a time order, use a chronological split instead. |
| Application rule (PRD FR-07) | Final exam marks for the term being predicted are never an input. |

## 13.8 Experiments, tuning, comparison and selection criteria

**Regression:** Linear Regression, Decision Tree, Random Forest, Gradient Boosting (plus a mean baseline).  
**Classification:** Logistic Regression, Decision Tree, Random Forest, Gradient Boosting (plus a majority-class baseline).

- 5-fold cross-validation on the training set; `GridSearchCV` or `RandomizedSearchCV` for hyperparameters (e.g. depth, number of trees, learning rate, regularisation `C`); class weighting for imbalance.
- Report every model on validation (and cross-validation mean ± std); report the **chosen** model on test.
- **Selection criteria (PRD §11.3):** (1) prediction error (RMSE, MAE) for regression; (2) **recall of the At Risk class** and macro-F1 for classification, not accuracy alone; (3) gap between train and validation (overfitting); (4) interpretability and SHAP compatibility; (5) inference simplicity. If a simpler model is within a small margin of the best, prefer it, and state the margin that was used.
- Record all runs in `metrics.json`; the API serves it through `/predictions/model-metrics`.

## 13.9 Explainability

- **Primary:** SHAP `TreeExplainer` for the selected tree-based regressor. Values are in marks points and sum with the base value to the prediction, matching the design's "+8.4 pts" display. For the classifier's probabilities, SHAP on the class probability is optional; the UI explanation is based on the regressor.
- **If SHAP cannot be installed or is too slow** in the project environment: (a) global permutation importance computed offline, saved with the artifact; (b) local per-feature contribution estimated by replacing one feature with its training mean and measuring the change in predicted marks, labelled "approximate" in the API (`method: "mean_substitution"`). For a Linear model, use coefficient × (value − mean).
- Contributions are returned with the statement: *model-based explanation, not proof of cause* (FR-09).
- `top_risk_factors` = features with the largest negative contributions, mapped to readable names; rule-based factors (attendance below threshold, declining trend) are added and labelled as rules.

## 13.10 Evaluation metrics

| Task | Metrics |
|---|---|
| Regression | MAE, MSE, RMSE, R² (RMSE and MAE headline; error also reported in marks points) |
| Classification | Accuracy, precision, recall, F1 per class and macro, confusion matrix (counts and normalised) |
| Diagnostics | Residual plot, calibration of probabilities (for the confidence display), learning curve if time allows |

**Confidence display:** the design's "Model Confidence" is shown as the predicted class's probability and labelled as such. It is not described as accuracy.

## 13.11 Persistence and FastAPI inference

- Save with Joblib: `regressor.joblib`, `classifier.joblib`, `metadata.json`, `metrics.json`, `feature_schema.json`, optional `shap_background.json`.
- Use only scikit-learn built-in transformers so the backend can load artifacts without importing `ml/` code.
- `metadata.json` records library versions; the backend warns if the runtime scikit-learn version differs from the training version (pickle compatibility risk).
- Semantic versioning (`v1.0.0`); `MODEL_VERSION` env selects the active one; old versions stay for reproducing stored predictions.

## 13.12 Prediction history

Every prediction stores the exact input snapshot, outputs, explanation and `model_version` (immutable). History views compare predictions over time; a new model version never rewrites old rows.

## 13.13 Limitations to document and display

Decision-support estimates, not final grades; trained on a dataset from a different population than your institution; possible demographic bias; limited features; small data may produce unstable class boundaries; confidence is a model probability; explanations are associations. A limitations paragraph appears on the prediction screens and in the model card.

---

# 14. Testing and Quality Assurance

## 14.1 Test types and tools

| Level | Scope | Tools |
|---|---|---|
| Frontend component | UI primitives, forms, tables, role-based nav, chart wrappers render | Vitest, React Testing Library, MSW for API mocks |
| Backend unit | Hashing, JWT, attendance %, marks validation, risk mapping, import validators, feature validation | Pytest |
| API integration | Every endpoint, success and failure paths, pagination | Pytest + HTTPX `AsyncClient` against `eduai_test` |
| Database | Index existence, unique constraints, TTL indexes, aggregation correctness | Pytest on a test database (separate Atlas database or local MongoDB), never on production data |
| Authentication | Login, logout/revocation, expiry, reset flow, pending/inactive accounts, brute-force throttle | Pytest |
| Authorization (RBAC) | Endpoint × role matrix; ownership/scope tests | Pytest parametrised matrix |
| ML pipeline | No leakage, reproducible split, artifact reload equality, schema validation, shape of outputs | Pytest in `ml/tests` and `backend/tests` |
| Model evaluation | Metrics reproduced from code on the saved test set; comparison table generated | `ml/src/evaluate.py` |
| End-to-end | Login → role flows in a real browser | Playwright (3 flows: admin, teacher, student) |
| UAT | Scripted tasks by 2–3 users per role | Checklist in `docs/testing/uat.md` |

## 14.2 Measurable acceptance criteria per module

| Module | Criteria (pass = all true) |
|---|---|
| Auth | 100 % of RBAC matrix cases return the expected status. A revoked token returns 401 immediately; logout twice returns 204 both times; a token issued before a password change, role change or deactivation returns 401; a revocation lookup failure returns 503, never 200; tokens with `alg: none`, another algorithm, or wrong `iss`/`aud` return 401; a user cannot revoke another user's token; no response contains `password_hash` or token hashes; reset and verification tokens work once and expire; five failed logins lock the email for 15 minutes. |
| Registration (D-01) | Student registration succeeds only when Student ID and registered email both match one active, unlinked record; every failure returns an identical response; a `role` field in the register body is rejected; the account is unusable until the emailed link is used once; a second registration for a linked record fails; teacher and admin accounts exist only through admin `POST /users`. |
| Engagement (D-03) | Study hours outside 0–80 or off the 0.5 step are rejected; participation must be a whole number 0–100; a student can write only their own hours; a teacher cannot write study hours; participation is limited to assigned classes; future periods and out-of-window edits are rejected; one record per period; source and period stored on every record; edits keep the old value in the audit log; prediction pre-fill averages equal hand calculations. |
| Classification and risk (D-04) | Category boundaries: 49.99 is At Risk, 50 is Average, 69.99 is Average, 70 is Good. Risk scores equal the four worked examples in 4.2.2; the At Risk floor applies; invalid settings are rejected (weights not summing to 100, cut-offs out of order); a settings change does not alter stored predictions; the mismatch warning appears when thresholds differ from the model's. |
| Users and structure | Duplicate email/class/term returns 409; deactivated users cannot log in; admin-only routes return 403 for other roles. |
| Students | CRUD works; search and filters return correct subsets on a 2,000-row fixture; teacher cannot access students outside assigned classes; student ids unique. |
| Attendance | Percentage equals hand-calculated values for ≥ 6 fixtures; re-saving the same day does not duplicate; future dates rejected; low-attendance flag follows the configured threshold. |
| Assignments / exams / records | `marks_obtained ≤ total_marks` enforced; bulk entry saves all rows or reports row errors; averages equal hand-calculated values; corrections are audited. |
| Dashboards | Each KPI equals the value computed directly in the database for a fixture; role scoping verified. |
| Analytics | Every chart endpoint returns data for filters, empty arrays for empty data; filter changes alter results. |
| ML training | Test metrics generated by script; all 8 models compared; leakage test passes; artifact reload gives identical predictions. |
| ML inference | Valid input returns all outputs in < 1 s on the dev machine (recorded, not assumed); invalid/missing input returns 422; prediction stored with model version. |
| Explainability | Contributions + base value reconstruct the predicted marks within tolerance (SHAP) or are labelled approximate; disclaimer present in every response. |
| Early warning / interventions | Batch run flags the expected students on a fixture; interventions follow status flow; student sees only visible ones. |
| Import | Invalid files rejected with clear errors; duplicates detected; confirm saves only valid rows; second import of same file creates no duplicates. |
| Reports | PDF and CSV generated for each report type; figures equal database values; unauthorised access returns 403. |
| UI | Pages match screenshots in layout and tokens; usable at 375 / 768 / 1280 px; keyboard focus visible; no console errors. |
| Security | No secrets in Git; `pip-audit` and `npm audit` high/critical findings resolved or documented; CORS limited to configured origins; uploads limited by size and type. |

## 14.3 Coverage targets

Backend services and core: ≥ 70 % line coverage; auth and RBAC: every protected endpoint covered; frontend: critical components and forms covered (no numeric target imposed on pages). These are targets to report, not guarantees.

## 14.4 Security test list

Unauthorised access (no token); wrong role; accessing another user's student id (IDOR); NoSQL injection attempts in filters (reject operators such as `$ne` in string fields); oversized or malformed upload; CSV formula injection in exported CSV (prefix cells starting with `= + - @`); token reuse after logout; password policy; error messages do not leak internals.

---

# 15. Deployment Strategy

Frontend and backend deploy independently (NFR-03). Suggested free or low-cost options for an FYP; the final choice is yours.

| Component | Suggested platform | Notes |
|---|---|---|
| Frontend | Vercel, Netlify or Cloudflare Pages | Static `dist/`; `VITE_API_BASE_URL` set at build; SPA fallback to `index.html`. |
| Backend | Render, Railway or Fly.io (container or Python service) | Start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`; model artifacts deployed in the repo or image under `MODEL_ARTIFACT_DIR`. |
| Database | MongoDB Atlas | Database user with least privilege; network allow-list set to the backend's egress IP (or controlled open access if the host has no fixed IP, with a strong password). |
| Models | Committed under `ml/artifacts/v1.0.0` (small `.joblib` files) and copied into the backend image | If files are large, use Git LFS or object storage. |

**Environment variables (backend):** `MONGODB_URI`, `DB_NAME`, `JWT_SECRET` (at least 32 random bytes), `JWT_EXPIRE_MINUTES` (default 60), `JWT_ISSUER`, `JWT_AUDIENCE`, `CORS_ORIGINS`, `MODEL_ARTIFACT_DIR`, `MODEL_VERSION`, `EMAIL_BACKEND` (`log` or `smtp`), `SMTP_HOST/PORT/USER/PASS`, `FRONTEND_URL`, `DEMO_MODE`, `LOG_LEVEL`.

**Production requirements:** HTTPS only; CORS restricted; security headers (`X-Content-Type-Options`, `Referrer-Policy`, CSP on the frontend host); `/docs` disabled or protected; structured request logging without personal data or secrets; error monitoring (e.g. Sentry free tier, optional); database backups (verify what the chosen Atlas tier offers; otherwise schedule `mongodump` exports and store them safely); health checks on `/health`; cold-start caveat of free hosts documented for the demo.

**Release steps:** merge to `main` → CI (lint, tests) → deploy backend → run `create_indexes.py` → deploy frontend → smoke test (login for each role, one attendance save, one prediction, one export) → tag release.

**CI (optional but recommended):** GitHub Actions workflow running backend tests (with a service MongoDB or Atlas test DB secret), frontend lint/test/build.

---

# 16. Development Dependencies

Status was read from `backend/venv` and `frontend/package.json`. **Nothing has been installed or removed.** Changes happen only in the named phase and after your approval.

## 16.1 Backend

| Package | Status | Plan |
|---|---|---|
| fastapi 0.168, uvicorn 0.56, starlette, pydantic 2.14, pydantic-settings, python-multipart, python-dotenv, anyio, email-validator | Mostly installed (`email-validator` not seen) | Keep; add `email-validator`. |
| pymongo 4.20.3 | Installed | Use `AsyncMongoClient`. |
| motor 3.7.1 | Installed | **Do not use**; omit from `requirements.txt`. |
| bcrypt 5.1.0 | Installed | Use directly (or switch to Argon2 `argon2-cffi`). |
| passlib 1.9.6 | Installed | Avoid unless verified with bcrypt 5.x. |
| python-jose 3.5.0 (+ ecdsa, rsa, pyasn1) | Installed | Replace with **PyJWT** (approval). |
| scikit-learn 1.10, numpy 2.5, pandas 3.1, scipy 1.18, joblib 1.6, threadpoolctl | Installed. **pandas and scikit-learn fail to import in the current venv** (Smart App Control). | Re-test in the new environment (D-17). |
| shap | **Missing** | Dry-run resolves `shap 0.54.1` (abi3 wheel) for Python 3.14 and 3.15 without `numba`. Install and test in the Phase 1 gate; fallback in 13.9. |
| openpyxl | **Missing** | Add (Phase 13). |
| reportlab | **Missing** | Add (Phase 13). |
| pytest, pytest-asyncio, pytest-cov, httpx | **Missing** | Add as dev deps (Phase 3). |
| pip-audit | Missing | Add for Phase 15. |
| matplotlib, seaborn, jupyter | Missing | Add in `ml/requirements.txt` (Phase 8). |

**Python:** the current venv is Python 3.15.2 and fails the smoke test (Section 4.4.6). Python 3.14 is recommended, pending your approval. The venv's `pyvenv.cfg` also records a different creation path. Create a new environment in Phase 1 and pin versions in `requirements.txt`.

## 16.2 Frontend

| Package | Status | Plan |
|---|---|---|
| react 19, react-dom, react-router-dom 7, axios, recharts 3, lucide-react | Installed | Keep. |
| vite 8, @vitejs/plugin-react | Installed | Keep. |
| tailwindcss + Vite plugin | **Missing** | Add (Phase 2). |
| Inter font package (e.g. `@fontsource-variable/inter`) | Missing | Add (Phase 2); removes Google Fonts dependency. |
| vitest, @testing-library/react, @testing-library/jest-dom, jsdom, msw | Missing | Add (Phase 2/15). |
| @playwright/test | Missing | Add (Phase 15, optional). |
| oxlint | Installed | Keep. |

No state-management or form libraries are planned.

## 16.3 Tools and services
Node.js and npm, Python (version confirmed in Phase 1), Git/GitHub, MongoDB Atlas, VS Code/Kiro, optional MongoDB Compass for inspection, optional Postman or an `.http` file collection.

---

# 17. Risk Assessment and Mitigation

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R-01 | No public dataset contains all six PRD features | High | High | Gate G-ML; outcomes A and B only in 13.1; synthetic data is not allowed; decide before Phase 10; document honestly. |
| R-02 | Small or noisy dataset gives weak models | Medium | High | Baselines; cross-validation; report limitations; do not overstate. |
| R-03 | Data leakage inflates metrics (e.g. earlier grades derived from the target) | Medium | High | Leakage tests; split rules; review features with you. |
| R-04 | SHAP cannot be installed or run in the final environment | Medium | Medium | Wheel resolves on Python 3.14 and 3.15 (dry-run, no `numba`). Test in the Phase 1 gate. Fallback methods in 13.9. |
| R-05 | Scope growth from design additions and missing screens | High | Medium | Priority tags: P0 (PRD acceptance), P1 (design-supported), P2 (nice to have: global search, notifications page, activity log). Cut P2 first. |
| R-06 | Many screens are not designed (admin, interventions, reports, history) | High | Medium | Compose from existing components; list each as a design addition; keep to the design system. |
| R-07 | Account-model confusion (self-registration vs admin-managed) | Low | High | Resolved by approved D-01. Covered by the Registration tests in 14.2. |
| R-08 | Dashboard performance on large data | Low | Medium | Indexes, `$match` first, pagination, caching only if measured as needed. |
| R-09 | Security mistakes (IDOR, weak JWT secret, leaked `.env`) | Medium | High | RBAC matrix tests, `.gitignore`, secret in env, dependency audits, Phase 15 review. |
| R-10 | Pickle/library version mismatch between training and serving | Medium | Medium | Record versions in metadata; same pinned versions; startup warning. |
| R-11 | Free-tier hosting cold starts or limits during demo | Medium | Low | Warm-up request before demo; recorded demo as fallback. |
| R-12 | Atlas network or credential problems | Medium | Medium | Test connectivity in Phase 1; allow-list documented; local MongoDB fallback for development. |
| R-13 | The Python 3.15.2 environment cannot load pandas and scikit-learn (observed) | Certain | High | D-17: new environment on Python 3.14 after your approval; smoke test gate in Phase 1. |
| R-14 | Design uses fabricated claims or metrics (SOC2/FERPA, dropout, LMS, SIS) | Certain | Medium | Remove or reword (Section 3, K-section). |
| R-15 | Ethical risk: predictions treated as final judgement about students | Medium | High | Visible limitations, human-in-loop wording, teacher-only generation, student view reworded supportively. |
| R-16 | Time overrun | Medium | High | Parallel ML track; phase gates; P2 cut list. |
| R-17 | Email delivery unavailable: it now blocks **student registration** (verification link) as well as password reset | Medium | High | Decide D-02 early; configure SMTP in Phase 1 or 3; development mode logs links; fallback: an Admin activates a pending student after checking identity offline (audited). |
| R-18 | Smart App Control also blocks the Python 3.14 binaries | Medium | High | Phase 1 smoke test. Fallbacks: WSL2 or Docker for backend and ML, cloud notebook for training, or a Windows setting change made by you (4.4.6). |
| R-19 | The risk scoring weights and cut-offs are untested heuristics and may mislabel students | Medium | Medium | Labelled as a screening aid; configurable; calibrated in Phase 12 with your approval; human review before any intervention. |
| R-20 | Self-reported study hours are inaccurate or gamed | Medium | Medium | Source stored on every value; averaged over several weeks; limitation documented; teacher cannot overwrite. |

---

# 18. Definition of Done

## 18.1 Per phase
- All tasks and endpoints of the phase implemented as listed.
- Tests for the phase written and passing; no failing tests elsewhere.
- No hard-coded demo data in shipped pages of that phase.
- UI matches the corresponding `screen.png` in layout, tokens and states (or the documented deviation).
- Role scoping verified for new endpoints.
- No secrets committed; lint passes.
- README/docs updated; phase checklist ticked; changes committed on a feature branch and merged.

## 18.2 Project-level (PRD §17 acceptance criteria)

| # | Criterion | Verified by |
|---|---|---|
| 1 | Users register and log in securely | Phase 3 tests |
| 2 | Each role accesses only permitted functionality | RBAC matrix |
| 3 | Admin manages users and academic structures | Phase 4 UAT |
| 4 | Teachers manage assigned students and records | Phase 5 tests |
| 5 | Students view own academic information | Phase 5–6 tests |
| 6 | Attendance percentages correct | Unit fixtures |
| 7 | Academic records added and updated | Phase 5 tests |
| 8 | CSV/Excel import with validation | Phase 13 tests |
| 9 | ≥ 2 ML algorithms compared per task | `metrics.json` (4 per task) |
| 10 | Predictions use real trained artifacts | Inference tests |
| 11 | Predictions show marks/category and risk indicators | UAT |
| 12 | Prediction history stored and accessible | Phase 11 tests |
| 13 | Analytics through interactive charts | Phase 7 UAT |
| 14 | Teachers record and track interventions | Phase 12 UAT |
| 15 | Reports generated and exported | Phase 13 tests |
| 16 | Application deployed and reachable in a browser | Phase 16 smoke test |

## 18.3 Documentation
Dataset card, model card, API docs (OpenAPI export), user guide per role, deployment guide, test report, list of design deviations and pending-decision outcomes.

---

# 19. Final Implementation Checklist

**Before development**
- [ ] Plan reviewed and approved
- [x] D-01, D-03, D-04, D-16, D-18 approved; D-17 approved conditionally
- [ ] D-15 pending until Phase 8; D-02 provider pending (needed before Phase 3 end-to-end tests)
- [ ] Proposed defaults confirmed by their needed-by phase (D-10 to D-13 before Phase 2, D-14 before Phase 4, D-05, D-06, D-09 before Phase 5, D-07, D-08 before Phase 12)
- [ ] Explicit go-ahead for Phase 1
- [ ] Atlas cluster available
- [ ] Git remote created

**Phase 1 – Foundation**
- [ ] `.gitignore`, README, repo committed
- [ ] New virtual environment created; `requirements.txt` pinned
- [ ] Dependency conflicts resolved (Motor, JWT, hashing)
- [ ] **Environment gate passed:** `check_env.py` (all packages, sklearn fit/save/load, SHAP, FastAPI client, PyMongo, hashing)
- [ ] FastAPI skeleton + `/health` with DB status
- [ ] `.env.example` files

**Phase 2 – Frontend foundation**
- [ ] Tailwind installed, tokens ported
- [ ] Icon map (Material → Lucide)
- [ ] UI primitives and chart wrappers
- [ ] AppShell, role navigation, 404
- [ ] Auth screens (login, register, forgot, reset) match design

**Phase 3 – Auth/RBAC**
- [ ] Register / login / logout / me / reset / change password
- [ ] Token revocation
- [ ] `require_roles` and scope helpers
- [ ] RBAC matrix test passing
- [ ] First admin script
- [ ] Student registration verified against Student ID and registered email, with email verification
- [ ] No public admin or teacher registration; admin-created teachers
- [ ] Logout revokes the presented token; password change, role change and deactivation invalidate older tokens; revocation fails closed

**Phase 4 – Database and structure**
- [ ] All collections and indexes
- [ ] Departments, subjects, terms, classes, settings
- [ ] Seed script (synthetic, labelled)
- [ ] Admin structure screens

**Phase 5 – Academic modules**
- [ ] Students (directory, profile, add/edit, deactivate)
- [ ] Attendance recording and summaries
- [ ] Assignments and scores
- [ ] Examinations and academic records
- [ ] Student weekly study-hours reporting and teacher participation recording, with validation, period and source
- [ ] Student read-only views

**Phase 6 – Dashboards**
- [ ] Admin, Teacher, Student dashboards from real data

**Phase 7 – Analytics**
- [ ] Performance and attendance analytics with filters

**Phase 8 – Dataset and EDA**
- [ ] Dataset Evaluation Report (every check in 4.4.5) and feature coverage table
- [ ] Dataset card
- [ ] Cleaned data and saved splits
- [ ] EDA notebook
- [ ] **Gate G-ML approved**

**Phase 9 – Models**
- [ ] 4 regression and 4 classification models compared
- [ ] Tuning, final selection with documented criteria
- [ ] Artifacts v1.0.0 + model card

**Phase 10 – Integration**
- [ ] Model loader, inference, validation
- [ ] Risk scoring service (policy v1); category and risk level reported separately
- [ ] Predict, features pre-fill, model-metrics
- [ ] Prediction screen

**Phase 11 – Explainability and history**
- [ ] Explanations in API and UI
- [ ] History list and trend
- [ ] Model performance panel

**Phase 12 – Early warning**
- [ ] At-risk dashboard (filtered by risk level) and batch prediction
- [ ] Risk policy calibration reviewed with you
- [ ] Interventions (create, update, timeline)
- [ ] Notifications

**Phase 13 – Import and reports**
- [ ] CSV/XLSX import with preview, mapping, duplicates, summary
- [ ] Six report types in PDF and CSV

**Phase 14 – Integration hardening**
- [ ] No mock data
- [ ] Role walk-throughs
- [ ] Responsive and accessibility pass

**Phase 15 – QA**
- [ ] All test levels run, results recorded
- [ ] Security checklist
- [ ] UAT completed

**Phase 16 – Deployment**
- [ ] Backend, frontend, database live over HTTPS
- [ ] Smoke test passed
- [ ] Documentation complete
- [ ] Final report material and demo prepared

---

*End of implementation plan. No development starts until you approve this document.*

---

# Appendix A. Implementation Readiness Report

## A.1 Verdict

**Ready to start Phase 1 on your go-ahead.** No decision blocks Phase 1. The plan is complete, internally consistent as checked in this revision, and approved in the areas below. Two things outside the plan can still stop progress: the Python 3.14 environment verification, and Smart App Control blocking native tooling. Both are tested at the start of Phase 1, before any application code is written.

## A.2 Decisions

| Group | Decisions |
|---|---|
| Approved | D-01, D-03, D-04, D-16, D-18 |
| Approved conditionally | D-17 (Python 3.14, only if the environment verification passes) |
| Pending | D-02 (email provider), D-15 (dataset, Phase 8) |
| Proposed default, not yet confirmed | D-05 to D-14. Needed-by phases are in 4.4.1. |

## A.3 Environment status (read-only checks)

| Item | Status |
|---|---|
| Python | 3.15.2 and 3.12.10 installed. **3.14 is not installed.** |
| Existing venv (3.15.2) | pandas and scikit-learn blocked by Smart App Control. Recreate on 3.14. |
| Node / npm | 26.13.1 / 11.20. Frontend build not yet run on this machine. |
| MongoDB | No local server or Docker. Atlas cluster needed. |
| Git | Repository on `main`, no commits, no remote. |
| WSL | Available (fallback for backend and ML if native binaries stay blocked). |
| Smart App Control | On. |

## A.4 What has been verified and what has not

| Verified | Not verified |
|---|---|
| The PRD was read completely. All 12 Stitch screens were read from their HTML and `DESIGN.md`; 2 of 12 screenshots were viewed. | The other 10 screenshots were not viewed. Layout details come from their HTML. |
| Wheel availability for the nine core packages on Python 3.14 and 3.15 (dry-run). | Whether those wheels load on this machine under Python 3.14. |
| FastAPI, Pydantic, PyMongo, NumPy, SciPy, Joblib, bcrypt import in the 3.15.2 venv. | scikit-learn model fit, SHAP, FastAPI test client request. |
| Collection design is internally consistent (16 collections, ER diagram, API, phases). | Index performance on realistic data volumes. |
| Risk policy arithmetic matches the worked examples. | The policy's usefulness on real students. It is an untested heuristic. |
| — | Any dataset. None has been selected or examined. |

## A.5 Open items by deadline

| Before | Item |
|---|---|
| Phase 1 start | Your go-ahead. |
| Phase 1 database task | Atlas cluster and connection string in `backend/.env` (your action). |
| Phase 2 | Confirm D-10, D-11, D-12, D-13. |
| Phase 3 end-to-end tests | Choose the email provider (D-02). |
| Phase 4 | Confirm D-14. |
| Phase 5 | Confirm D-05, D-06, D-09. |
| Phase 8 gate | Approve the dataset (D-15). |
| Phase 12 | Confirm D-07, D-08; review risk policy calibration. |

## A.6 Top open risks

| Risk | Where tracked |
|---|---|
| Smart App Control blocks Python 3.14 or frontend native binaries | R-18, 4.6 |
| No suitable dataset contains the needed features | R-01, Gate G-ML |
| Email provider not chosen in time | R-17, 4.4.7 |
| Risk scoring weights are unvalidated | R-19 |
| Many screens are not in the Stitch export (admin, interventions, reports, history, study hours, participation) | R-06, audit table |

## A.7 What happens on your go-ahead

1. Create `.gitignore` and `README.md`, and make the first commits (separate commits for `PRD.MD`, `design-preference/`, `frontend/`, `docs/`, `ml/`).
2. Install Python 3.14 and create a new virtual environment. **This changes your machine, and happens only after your go-ahead.**
3. Run `check_env.py` and report the result to you before continuing. If it fails, I stop and ask.
4. Scaffold the backend (`/health`, settings, database client), `.env.example` files, and the pluggable `log` email module.
5. Run `npm run build` once and report.
6. Stop at the end of Phase 1 for your approval before Phase 2.

## A.8 Plan integrity

| Check | Result |
|---|---|
| Sections | 19 plus this appendix |
| Implementation phases | 16 |
| Mermaid diagrams | 5 (authentication, data management, prediction, architecture, database) |
| MongoDB collections | 16 |
| Audit table rows | 75 |
| `PRD.MD` and `design-preference/` | Unchanged |
| Application code, installed packages, deployments | None |
