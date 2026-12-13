# Edu.AI

AI-powered student performance prediction and academic analytics platform (university final year project).

| Source of truth | File |
|---|---|
| Product requirements | `PRD.MD` |
| Implementation plan (Revision 3) | `implementation_plan.md` |
| UI/UX reference (Google Stitch export, read-only) | `design-preference/` |

## Status

Phases 1 to 5 (foundation, UI shell, authentication and RBAC, academic structure, core academic records) are complete.
Phase 6 (role dashboards, institution time zone, coordinated student/account deactivation) is implemented and awaiting
approval; see `docs/testing/phase6_report.md`. After installing, an administrator should set the institution time zone in
Settings → Institution: until it is set, any date that is today somewhere in the world counts as today.
Machine-learning work is **pending**: scikit-learn and SHAP are blocked by Windows Smart App Control on the
development machine (`docs/testing/environment_check.md`). Smart App Control is not to be disabled.

## Layout

```
backend/    FastAPI application (app/), scripts/, tests/, requirements*.txt, .env.example
frontend/   React + Vite application
ml/         Offline ML workspace (pending)
docs/       API notes, architecture, ML documents, test reports, user guide
design-preference/   Stitch export (do not edit)
```

## Backend (Windows PowerShell, Python 3.14)

```powershell
cd backend
# first time only
python -m venv venv
venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-dev.txt

# configuration: copy .env.example to .env and fill it in. Never commit .env.
venv\Scripts\python.exe scripts\check_config.py --ping     # validates config, prints no secrets

# run the API
venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --port 8000
# open http://localhost:8000/health

# tests (never read .env, never contact Atlas)
venv\Scripts\python.exe -m pytest
```

Settings are read from `backend/.env` (`backend/venv/.env` is still read as a legacy fallback).

### Authentication setup (Phase 3)

```powershell
cd backend
venv\Scripts\python.exe scripts\create_indexes.py                                   # idempotent; indexes only
venv\Scripts\python.exe scripts\create_admin.py --email you@institution.edu --name "Your Name"   # hidden password prompt
```

- There is no public admin or teacher registration. The first admin comes from `create_admin.py`; admins create teachers
  (and other admins) in the API, which returns a one-time temporary password that must be changed at first sign-in.
- Students register with an existing Student ID **and** registered email, then verify through an emailed link plus their password.
  The student record must already exist (created in the Student Directory) for registration to match.
- **Email (decision D-02) is log-only.** Verification and reset links are written to the backend log, nothing is delivered, and API
  responses report `"email_delivery": "log_only"`. A real provider is required before testing with real mailboxes or real users.
- Real-MongoDB repository tests (throwaway database, dropped afterwards): `$env:EDUAI_RUN_MONGO_TESTS="1"; venv\Scripts\python.exe -m pytest tests/test_repository_contract.py tests/test_academic_contract.py tests/test_records_contract.py`
- Student records are created in the Student Directory (administrators, or teachers for their own classes). The Student ID is
  generated; the student then registers with that ID and their registered email.

### Database schema (Phase 4)

```powershell
cd backend
venv\Scripts\python.exe scripts\create_indexes.py --check   # read-only report of missing collections, indexes and validators
venv\Scripts\python.exe scripts\create_indexes.py           # additive and idempotent: creates what is missing, never changes documents
```

All 16 approved collections (D-18), their indexes and the validators for the academic-structure collections are defined in
`backend/app/db/indexes.py`. There is no seed or demo-data script: academic records are not fabricated.

## Frontend

```powershell
cd frontend
npm install
npm run dev      # http://localhost:5173
npm run lint
npm run test
npm run build
npm run verify:bundle   # proves no development-only preview code is in dist/
```

Copy `frontend/.env.example` to `frontend/.env.local` to set `VITE_API_BASE_URL`.

## Rules

- No secrets in Git. `.env` files are ignored; only `.env.example` files are committed.
- Do not edit `PRD.MD` or `design-preference/`. Changes to `implementation_plan.md` need approval.
- ML packages are in `backend/requirements-ml.txt` and are not part of the normal setup (pending).
