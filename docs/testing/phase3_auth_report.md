# Phase 3 — Authentication and RBAC: verification report

Date: December 13, 2026. All numbers below come from runs on the development machine (Windows, Python 3.14.10, Node 26).

## Automated tests

| Suite | Result |
|---|---|
| Backend unit + integration (in-memory repositories) | 261 passed, 16 skipped (the skipped ones are the real-MongoDB variants) |
| Repository contract tests against a real MongoDB throwaway database (`EDUAI_RUN_MONGO_TESTS=1`) | 29 passed, 1 skipped (index test has no in-memory variant) |
| Frontend (Vitest + Testing Library) | 123 passed in 11 files |
| Frontend lint (oxlint) | 0 errors, 0 warnings |
| Production build | passes |
| `npm run verify:bundle` (12 development-only markers) | none found in `dist/` |

## End-to-end runs (real stack, throwaway Atlas database, dropped afterwards)

| Run | Result |
|---|---|
| API end to end (scripts, uvicorn, httpx): admin, teacher, student registration and verification, logout, reset, deactivation, lockout, CORS, database state, log secrecy | 46 / 46 checks passed |
| Browser end to end (headless Edge driving the real React app against the real backend) | 37 / 37 checks passed |

Screenshots from the browser run: `docs/testing/phase3-screenshots/`.

## Requirements covered (implementation_plan.md Phase 3, 6.5, 14.2)

| Requirement | Evidence |
|---|---|
| bcrypt hashing (cost 12; production refuses less), 72-byte limit enforced, no truncation | `tests/unit/test_security.py` |
| JWT HS256 pinned; `sub`, `jti`, `iat`, `exp`, `iss`, `aud` required; `alg: none`, HS384/HS512, wrong secret, issuer, audience, tampering, missing claims, wrong types rejected | `test_security.py`, `test_security_negative.py` |
| Six-step validation order; role read from the database on every request (a forged "admin" claim does nothing) | `test_security_negative.py` |
| Revocation lookup failure fails closed (503), never allows the request | `test_security_negative.py` |
| `tokens_valid_after`: password change, reset, role change, deactivation, sign-out-everywhere, temporary password; boundary-second behaviour | `test_password_flows.py`, `test_users_admin.py`, `test_security_negative.py` |
| Logout revokes only the presented token, idempotent, no jti from the body, TTL record outlives the token | `test_login_session.py` |
| D-01 registration: Student ID **and** registered email, active and unlinked record, identical response for every outcome, no `role` field, rate limits | `test_registration.py` |
| Verification requires the emailed token **and** the registration password (prevents activation by an attacker who knows a victim's Student ID and email) | `test_registration.py::test_attacker_who_registers_...` |
| Atomic, single student-to-account link (concurrency tested on real MongoDB) | `test_repository_contract.py` |
| Login lockout 5 failures / 15 minutes, generic message, per-IP rate limit | `test_login_session.py` |
| Admin creates teachers (approved by creation), one-time temporary password, forced change at first sign-in, last-admin and self-lockout protection | `test_users_admin.py` |
| RBAC matrix: every user-management endpoint x anonymous / student / teacher / admin | `test_users_admin.py::test_user_management_is_admin_only` |
| No passwords, JWTs, reset or verification tokens, hashes, JWT secret or database credentials in responses or logs | `test_security_negative.py`, both end-to-end runs |
| Frontend: real sign-in, sessionStorage by default and localStorage only with "Remember me", 401 clears the session, forced password change cannot be skipped, server-reported role drives navigation | `src/app/guards.test.jsx`, `src/features/auth/auth.test.jsx`, browser run |
| Development preview removed from production builds | `npm run verify:bundle` |

## Email: what is and is not verified

The log-only provider is used. **No email has been delivered by any test.** The tests verify that the right message and link are
produced and that API responses report `email_delivery: "log_only"`, and the UI says so. End-to-end verification and password reset
with real mailboxes are **not tested** and need the D-02 provider.

## Known limits (accepted for this phase)

- Rate limits are kept in process memory: they reset on restart and are not shared between several backend instances. The per-account
  login lock is stored in MongoDB and is not affected.
- The client IP is the direct peer address. Behind a reverse proxy every request would share one IP until trusted proxy headers are configured (Phase 16).
- A token is valid until it expires (60 minutes) unless revoked; there is no refresh token (the PRD defines none).
- The token is kept in browser storage, so script injection (XSS) on the page could read it. Mitigations: no raw HTML rendering, short lifetime,
  server-side revocation; a Content-Security-Policy is to be set on the production host (Phase 16).
- `teacher_profile.department_id` is checked for format only. It is checked against departments once that collection exists (Phase 4).
