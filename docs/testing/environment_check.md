# Environment Check: Python 3.14 (Phase 1 gate, decision D-17)

**Result: FAILED for scikit-learn and SHAP.** Python 3.14.10 installs and runs, and 7 of the 9 required packages work. scikit-learn cannot be imported because Windows Smart App Control blocks one of its compiled files. SHAP depends on scikit-learn, so it is blocked too. Smart App Control was **not** changed.

Machine-readable results: `docs/testing/environment_check.json`. Script: `backend/scripts/check_env.py`.

## 1. Environment

| Item | Value |
|---|---|
| Python | 3.14.10 (official Python Software Foundation build, installed with `winget`, per-user, installer hash verified) |
| Interpreter used | `E:\Vibe Coding\Edu.AI\backend\venv\Scripts\python.exe` (inside the virtual environment) |
| OS | Windows 11, build 10.0.26300 |
| Smart App Control | On (enforcing) |
| Other Python versions | 3.15.2 and 3.12.10 are still installed and untouched |
| Old 3.15.2 virtual environment | Moved, not deleted: `E:\Vibe Coding\Edu.AI.old-venv-py315` (outside the repository) |
| `.env` | Restored into the new `backend/venv` and verified byte for byte (SHA-256 identical). Contents were never displayed. |

## 2. Package versions installed (binary wheels only)

| Package | Version |
|---|---|
| fastapi | 0.168.0 |
| pydantic | 2.14.4 (pydantic-core 2.50.5) |
| pymongo | 4.20.3 |
| numpy | 2.5.5 |
| scipy | 1.18.1 |
| pandas | 3.1.2 |
| scikit-learn | 1.10.0 |
| shap | 0.54.1 (slicer 0.0.8, tqdm 4.70.1, cloudpickle 3.1.3) |
| joblib | 1.6.0 |

Automatic dependencies: annotated-doc 0.0.7, annotated-types 0.8.0, anyio 4.16.0, colorama 0.4.6, dnspython 2.9.2, idna 3.22, narwhals 2.31.0, opentelemetry-api 1.46.1, packaging 26.4, python-dateutil 4.0.0, starlette 1.10.0, threadpoolctl 3.8.0, typing-extensions 4.16.0, typing-inspection 0.4.5, tzdata 2026.6.

No unrelated packages were installed.

## 3. Check results (18 checks: 14 passed, 4 failed)

| Check | Result | Note |
|---|---|---|
| Python version is 3.14 | PASS | 3.14.10 |
| Running inside the virtual environment | PASS | |
| Import FastAPI | PASS | 0.168.0 |
| Import Pydantic | PASS | 2.14.4 |
| Import PyMongo | PASS | 4.20.3 |
| Import NumPy | PASS | 2.5.5 |
| Import SciPy | PASS | 1.18.1 |
| Import Pandas | PASS | 3.1.2 (this was blocked under Python 3.15.2) |
| Import scikit-learn | **FAIL** | Blocked by Windows policy |
| Import SHAP | **FAIL** | Blocked (imports scikit-learn) |
| Import Joblib | PASS | 1.6.0 |
| NumPy + SciPy computation | PASS | |
| Pandas group-by | PASS | |
| Pydantic validation | PASS | coercion and range check |
| FastAPI app, called through ASGI | PASS | GET 200, POST 200, invalid body 422 |
| PyMongo `AsyncMongoClient` construct and close | PASS | no connection attempted |
| scikit-learn train + Joblib save and reload | **FAIL** | Blocked by Windows policy |
| SHAP `TreeExplainer` smoke test | **FAIL** | Blocked by Windows policy |

The model training, serialization and SHAP checks **did not run**. Their result is "blocked", not "wrong". They use random synthetic data and are not project results.

**Script note:** the first run also showed a FastAPI failure caused by a bug in my own script (a locally defined model plus postponed annotations). I fixed the script and re-ran. The table above is from the second run.

## 4. What Windows blocked

Source: the Windows Code Integrity event log (event 3077, "blocked"). Files under this project:

| File | Effect |
|---|---|
| `sklearn\utils\_isfinite.cp314-win_amd64.pyd` | **Fatal.** scikit-learn cannot import. Other scikit-learn files may be blocked as well, because the import stops at the first failure. |
| `bson\_cbson.cp314-win_amd64.pyd` | Optional C accelerator for BSON. PyMongo still imports and uses its pure-Python version (slower). |
| `pymongo\_cmessage.cp314-win_amd64.pyd` | Optional C accelerator. Same effect. |
| `backend\venv\Scripts\pip.exe` | The `pip.exe` launcher is blocked. `python -m pip` works. |
| (earlier, Python 3.15 only) `pandas\_libs\join`, `sklearn\__check_build\_check_build` | Why 3.15.2 failed. |

Smart App Control judges each compiled file by signature and reputation. It has no per-application allow list. Whether a file is allowed does not depend on the Python version alone.

## 5. Conclusion

- **Python 3.14.10 is usable** for FastAPI, Pydantic, PyMongo (pure-Python mode), NumPy, SciPy, Pandas and Joblib on this machine.
- **scikit-learn and SHAP cannot run on this Windows installation.** Because the machine-learning model is the core of Edu.AI, the D-17 environment gate is **not passed** for the full stack.
- Smart App Control was left on, as instructed.

## 6. Recommended fallback

1. **WSL2 with Ubuntu (recommended).** Run the backend and all ML work (Phases 8 to 11) inside Linux. Linux binaries are not subject to Smart App Control. The React frontend can stay on Windows. Prerequisites: **WSL is not installed** (only the `wsl.exe` stub exists), installing it needs an administrator prompt and probably a restart, and virtualization must be enabled in the BIOS.
2. **Docker.** Not installed either. Docker Desktop normally uses WSL2, so it depends on option 1 and adds a licence check.
3. **Cloud notebook for training only** (for example a hosted Jupyter service). This covers Phases 8 and 9 but not running the API locally with the model.
4. **Windows-side backend work that does not need scikit-learn** (authentication, records, dashboards, CRUD) can continue in this 3.14 venv. The prediction service (Phase 10) and SHAP (Phase 11) would still need Linux.

I did not try other scikit-learn versions. A different build might pass or might be blocked on another file. Treat that as an experiment, not a plan.

## 7. Changes made to the machine and project

| Change | Detail |
|---|---|
| Installed | Python 3.14.10 (per-user) |
| Moved | Old venv to `E:\Vibe Coding\Edu.AI.old-venv-py315` (it still holds a copy of `.env`) |
| Created | New venv at `backend/venv`, `backend/scripts/check_env.py`, `docs/testing/environment_check.md`, `docs/testing/environment_check.json` |
| Not changed | Smart App Control, PRD.MD, `design-preference/`, `frontend/`, `implementation_plan.md`, MongoDB configuration, Python 3.15.2 and 3.12.10 |
| Not started | Backend scaffolding, frontend work, MongoDB setup, other phases |
