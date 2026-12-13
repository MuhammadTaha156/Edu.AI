# Phase 4: Database design and academic management, verification report

Date: December 13, 2026. Every number below comes from runs on the development machine (Windows, Python 3.14.10, Node 26.13.1).
Scope: implementation_plan.md Revision 3, Phase 4, and the 16-collection design approved in D-18.

## 1. Results

| Suite | Result |
|---|---|
| Backend unit and integration tests (in-memory repositories) | 386 passed, 29 skipped (the skipped tests are the real-MongoDB variants) |
| Real-MongoDB contract tests (`EDUAI_RUN_MONGO_TESTS=1`, throwaway database, dropped afterwards) | 51 passed, 4 skipped (in-memory variants of MongoDB-only checks) |
| Frontend tests (Vitest and Testing Library) | 160 passed in 14 files (123 from Phase 3, 37 new) |
| Frontend lint (`oxlint --deny-warnings`) | 0 errors, 0 warnings |
| Production build, then `npm run verify:bundle` | builds; no development-only markers in `dist/` |
| API end to end (real uvicorn, real Atlas throwaway database) | 49 / 49 checks passed |
| Browser end to end (headless Edge, real React app, real backend, throwaway database) | 28 / 28 checks passed |

The Phase 3 tests all still pass.

Screenshots from the browser run are in `docs/testing/phase4-screenshots/` (18 images). Screenshot 08 shows a temporary password. It
belonged to a throwaway database that was dropped after the run, so the account no longer exists.

## 2. Collections (D-18): 16 in total

`users`, `revoked_tokens`, `students`, `departments`, `subjects`, `academic_terms`, `classes`, `attendance`, `assignments` (scores
embedded), `academic_records`, `student_engagement`, `predictions`, `interventions`, `notifications`, `audit_logs`, `system_settings`.
They are defined once in `backend/app/db/indexes.py` (`ALL_INDEXES`). An assertion fails at import time if the count is not 16.

Phase 4 uses departments, subjects, academic terms, classes, system settings and audit logs. The other collections exist, with their
indexes and no documents, and are filled from Phase 5 onwards.

## 3. Indexes added in Phase 4

| Collection | Index | Purpose |
|---|---|---|
| departments | `uq_departments_name` (unique, case-insensitive collation) | "Computer Science" and "computer science" cannot both exist |
| departments | `uq_departments_code` (unique), `ix_departments_status` | codes are stored in capitals |
| subjects | `uq_subjects_code` (unique), `ix_subjects_department` | |
| academic_terms | `uq_terms_year_term` (unique) | one Fall, Spring and Summer per academic year |
| academic_terms | `uq_terms_single_current` (unique, partial on `is_current: true`) | the database itself allows at most one current term |
| academic_terms | `ix_terms_start` | newest-first listing |
| classes | `uq_classes_name_section_year` (unique, case-insensitive) | class name + section + academic year |
| classes | `ix_classes_teachers`, `ix_classes_department`, `ix_classes_subjects` | teacher scoping ("my classes") and filters |
| students, attendance, assignments, academic_records, student_engagement, predictions, interventions, notifications, audit_logs | see `indexes.py` | created now so later phases start with the planned indexes; nullable unique fields use partial indexes, not sparse ones |

## 4. Validators

`$jsonSchema` validators (`validationLevel: strict`, `validationAction: error`) are on **departments, subjects, academic_terms,
classes and system_settings only**. The authentication collections from Phase 3 get no validator, so existing user documents can
never be rejected on update. Their rules stay in the API layer. The API end-to-end run confirms that the validator rejects a malformed
department written directly to MongoDB, bypassing the API.

## 5. Migration of the real database (`edu_ai`)

| Step | Result |
|---|---|
| Before: `create_indexes.py --check` (read-only) | 18 items missing: 12 collections, the missing `students` and `audit_logs` indexes, 5 validators |
| Apply: `create_indexes.py` | additive only. It created 12 collections, the indexes and 5 validators, and changed no documents |
| After: `--check` | "Up to date." |
| Data preserved | `users`: 2 documents, both active administrators (unchanged). `audit_logs`: 2 documents (unchanged). All other collections are empty. |
| Leftover test databases | none |

Nothing was deleted or reset. The script is idempotent; running it again changes nothing.

## 6. Schema and behaviour decisions

| Decision | Reason |
|---|---|
| The current term is derived from `academic_terms.is_current`. `system_settings` does not store `current_term_id`. | One source of truth; the plan's `current_term_id` would have needed two writes to stay in step. |
| Terms cannot overlap (409). Their dates must fall in year Y or Y+1 of academic year "Y-(Y+1)", and a term lasts at most 366 days. `academic_year` and `term` cannot change after creation. | Classes refer to the academic year, so renaming a term would silently move classes. |
| A class needs at least one term in its academic year (422). | Prevents classes in years that do not exist. |
| New references (teacher, subject, department, department head) must be active. Existing references may stay after the target becomes inactive. | Deactivating a teacher does not break the classes they taught. Nothing cascades and nothing is deleted; status fields are used instead. |
| Teachers see only classes whose `teacher_ids` contain them. Any other class returns 404, not 403. | The response does not reveal that the class exists. |
| Settings: reading never writes. Defaults apply until the first save, and the first save stores a complete document. `risk_policy.version` is managed by the server and increases only when the policy actually changes. | Version history stays meaningful for Phase 10 predictions. |
| `participation_max` is fixed at 100 (D-03) and rejected if sent. | Approved D-03. |
| Teachers and students get a public settings view: thresholds, attendance, current term. | Least privilege. |
| Every write records an audit entry (`department.*`, `subject.*`, `term.*`, `class.*`, `settings.update`). Secret-looking metadata keys are dropped. `GET /audit-logs` is administrator only. | PRD audit requirement. |

## 7. Deviations from the plan (for approval)

1. **No seed script.** `scripts/seed_demo_data.py` would generate students, attendance and marks, which conflicts with "do not invent
   or fabricate academic records". It is not built and needs a decision.
2. **Class roster deferred.** `GET /classes/{id}/students` (roster with attendance %) moves to Phase 5, which builds the student and
   attendance modules it depends on. The class detail shows a student count, which is 0 today.
3. **Current term derived, not stored** (section 6).
4. **Threshold-mismatch warning deferred.** No trained model exists (ML is blocked by Smart App Control), so `model.status` is
   `not_available` and `warnings` is empty. The Settings page says so.

## 8. Role-based authorization (verified by tests and the end-to-end runs)

| Endpoint group | Admin | Teacher | Student | Anonymous |
|---|---|---|---|---|
| Departments, subjects: read | yes | yes | 403 | 401 |
| Terms: read | yes | yes | yes | 401 |
| Classes: read | all | own only (others 404) | 403 | 401 |
| Departments, subjects, terms, classes: write | yes | 403 | 403 | 401 |
| Settings: read | full view | public view | public view | 401 |
| Settings: write; audit log; user management | yes | 403 | 403 | 401 |

## 9. Frontend (design additions: none of these screens exist in Stitch)

- **Classes** (`/classes`). Administrators get tabs for Classes, Subjects, Departments and Academic terms, and the open tab is kept in
  `?tab=`. Lists are server-paginated with debounced search and filters. Forms validate on the client with the same rules as the
  server, and server field errors, including duplicates, appear next to the field. Class forms assign teachers and subjects from
  searchable checkbox lists. Teachers get a read-only **My Classes** with a detail view.
- **Users & Teachers** (`/users`, administrators only). Search and filter by role and status. Create teacher or administrator accounts;
  the one-time temporary password is shown once with a copy button. Edit name, phone, role, status and teacher profile, including
  the department. Sign the user out everywhere, issue a new temporary password, deactivate after confirmation, or reactivate. The
  form blocks changing your own role or status, and the server's last-administrator rule is shown when it applies.
- **Settings** (`/settings`). Administrators edit the four groups separately. The client checks that the weights add up to 100,
  shows a live total, and checks the order of the thresholds. The page shows the policy version, the default/last-saved state, the
  model note and the current term. Teachers and students see the thresholds and the current term read-only.

## 10. Known limits

- The production JavaScript bundle is 508 kB minified (158 kB gzip), just over Vite's 500 kB advisory warning. Route-level code
  splitting can be added later if load time matters.
- Lists that feed pickers (departments, active teachers, subjects) load at most 500 items each.
- Email remains log-only (D-02). Phase 4 sends no email.

## 11. Files

Backend, new: `app/core/pagination.py`, `app/repositories/{collection,academic}.py`, `app/routers/{academic,settings}.py`,
`app/schemas/{academic,settings,audit}.py`, `app/services/{common,audit,academic_service,settings_service}.py`, `tests/memory_db.py`,
`tests/structure_helpers.py`, `tests/integration/test_{departments_subjects,terms_classes,settings_audit}.py`, `tests/test_academic_contract.py`.
Backend, changed: `app/core/deps.py`, `app/db/indexes.py`, `app/main.py`, `app/repositories/{base,container,mongo}.py`,
`app/services/user_service.py` (department check on teacher profiles), `scripts/create_indexes.py` (adds `--check`), `tests/fakes.py`.

Frontend, new: `src/api/{academic,settings,users}.js`, `src/hooks/{usePagedList,useDebounced}.js`, `src/components/ui/{CheckboxList,FormModal}.jsx`,
`src/features/structure/*` (StructurePage, ClassesTab, SubjectsTab, DepartmentsTab, TermsTab, shared, utils, tests),
`src/features/users/*`, `src/features/settings/*`. Changed: `src/app/router.jsx`, `src/app/navigation.js` (teacher title
"My Classes"; roster endpoint noted as Phase 5), `src/lib/errors.js` (conflict details map to fields).
