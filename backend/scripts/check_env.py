"""Edu.AI environment check (Phase 1 environment gate, decision D-17).

Verifies that the Python interpreter and the core library stack work together.
All data used here is random SYNTHETIC smoke-test data. It is not project data
and no model produced here is used by the application.

It does not read .env, does not connect to MongoDB and does not touch the network.

Usage (from the repository root, with the project venv active):
    python backend/scripts/check_env.py --expect 3.14 --json docs/testing/environment_check.json

Exit codes: 0 = all checks passed, 1 = at least one check failed,
            2 = wrong Python version.
"""
import argparse
import asyncio
import importlib
import importlib.metadata as md
import json
import os
import platform
import sys
import tempfile
import traceback

RESULTS: list[dict] = []

# Library -> distribution name used for the version lookup.
STACK = [
    ("fastapi", "fastapi"),
    ("pydantic", "pydantic"),
    ("pymongo", "pymongo"),
    ("numpy", "numpy"),
    ("scipy", "scipy"),
    ("pandas", "pandas"),
    ("sklearn", "scikit-learn"),
    ("shap", "shap"),
    ("joblib", "joblib"),
]


def record(name: str, ok: bool, detail: str = "", category: str = "") -> None:
    RESULTS.append({"check": name, "ok": ok, "detail": detail, "category": category})
    flag = "PASS" if ok else "FAIL"
    extra = f" [{category}]" if category else ""
    print(f"[{flag}] {name}{extra}" + (f" - {detail}" if detail else ""))


def classify(exc: BaseException) -> str:
    text = f"{type(exc).__name__}: {exc}"
    if "Application Control" in text or "blocked this file" in text:
        return "blocked_by_windows_policy"
    if isinstance(exc, ModuleNotFoundError):
        return "not_installed"
    return "error"


def run(name: str, fn) -> None:
    try:
        detail = fn()
        record(name, True, detail or "")
    except BaseException as exc:  # noqa: BLE001 - we want to report everything
        record(name, False, f"{type(exc).__name__}: {str(exc)[:300]}", classify(exc))
        if os.environ.get("CHECK_ENV_TRACE"):
            traceback.print_exc()


def smart_app_control_state() -> str:
    if platform.system() != "Windows":
        return "n/a (not Windows)"
    try:
        import winreg

        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\CI\Policy")
        value, _ = winreg.QueryValueEx(key, "VerifiedAndReputablePolicyState")
        return {0: "off", 1: "on (enforcing)", 2: "evaluation"}.get(value, f"unknown({value})")
    except OSError as exc:
        return f"unreadable ({exc.__class__.__name__})"


# ----------------------------------------------------------------- import checks
def make_import_check(module: str, dist: str):
    def _check() -> str:
        mod = importlib.import_module(module)
        version = getattr(mod, "__version__", None) or md.version(dist)
        return f"{dist} {version}"

    return _check


# ----------------------------------------------------------------- functional checks
def check_numpy_scipy() -> str:
    import numpy as np
    from scipy import stats

    rng = np.random.default_rng(0)
    a = rng.random(200)
    b = a * 2 + rng.normal(0, 0.01, 200)
    r = stats.pearsonr(a, b)[0]
    assert r > 0.99, r
    return f"pearson r={r:.4f}"


def check_pandas() -> str:
    import pandas as pd

    df = pd.DataFrame({"g": ["a", "b", "a", "b"], "v": [1.0, 2.0, 3.0, 4.0]})
    out = df.groupby("g")["v"].mean().to_dict()
    assert out == {"a": 2.0, "b": 3.0}, out
    return f"groupby ok {out}"


def check_pydantic() -> str:
    from pydantic import BaseModel, Field, ValidationError

    class Probe(BaseModel):
        hours: float = Field(ge=0, le=80)

    assert Probe(hours="12.5").hours == 12.5
    try:
        Probe(hours=99)
    except ValidationError:
        return "coercion and range validation ok"
    raise AssertionError("range validation did not fire")


async def _asgi_call(app, method: str, path: str, body=None):
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": [(b"host", b"testserver"), (b"content-type", b"application/json")],
        "client": ("127.0.0.1", 1),
        "server": ("testserver", 80),
    }
    payload = json.dumps(body).encode() if body is not None else b""
    sent = {"done": False}
    status = {"code": None}
    chunks: list[bytes] = []

    async def receive():
        if not sent["done"]:
            sent["done"] = True
            return {"type": "http.request", "body": payload, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        if message["type"] == "http.response.start":
            status["code"] = message["status"]
        elif message["type"] == "http.response.body":
            chunks.append(message.get("body", b""))

    await app(scope, receive, send)
    return status["code"], b"".join(chunks)


def check_fastapi() -> str:
    # Calls the ASGI app directly so no extra test-client package (httpx) is needed.
    from fastapi import FastAPI
    from pydantic import BaseModel

    class Echo(BaseModel):
        value: int

    app = FastAPI()

    @app.get("/ping")
    async def ping():
        return {"ok": True}

    @app.post("/echo")
    async def echo(item: Echo):
        return {"value": item.value + 1}

    async def go():
        s1, b1 = await _asgi_call(app, "GET", "/ping")
        s2, b2 = await _asgi_call(app, "POST", "/echo", {"value": 41})
        s3, _ = await _asgi_call(app, "POST", "/echo", {"value": "not-a-number"})
        return (s1, json.loads(b1)), (s2, json.loads(b2)), s3

    r1, r2, r3 = asyncio.run(go())
    assert r1 == (200, {"ok": True}), r1
    assert r2 == (200, {"value": 42}), r2
    assert r3 == 422, r3
    return "GET 200, POST 200, invalid body 422"


def check_pymongo() -> str:
    # Constructs an async client object only. No connection is attempted.
    from pymongo import AsyncMongoClient

    async def go():
        client = AsyncMongoClient("mongodb://localhost:27017", connect=False)
        _ = client.get_database("smoke_test")["probe"]
        await client.close()

    asyncio.run(go())
    return "AsyncMongoClient constructed and closed (no connection attempted)"


def _synthetic_data(n: int = 400):
    import numpy as np
    import pandas as pd

    rng = np.random.default_rng(42)
    X = pd.DataFrame(rng.random((n, 6)) * 100, columns=[f"f{i}" for i in range(6)])
    y = (0.3 * X["f0"] + 0.4 * X["f1"] + 0.2 * X["f2"] + rng.normal(0, 3, n)).clip(0, 100)
    return X, y


def check_sklearn_train_serialize() -> str:
    import joblib
    import numpy as np
    import sklearn
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import GradientBoostingClassifier, RandomForestRegressor
    from sklearn.metrics import mean_absolute_error
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    X, y = _synthetic_data()
    cols = list(X.columns)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, random_state=0)

    def pre():
        return ColumnTransformer([("s", StandardScaler(), cols)])

    reg = Pipeline([("pre", pre()), ("m", RandomForestRegressor(n_estimators=40, random_state=0))]).fit(Xtr, ytr)
    labels = np.digitize(y, [50, 70])  # three classes, synthetic
    Xtr2, Xte2, ltr, lte = train_test_split(X, labels, test_size=0.25, random_state=0, stratify=labels)
    clf = Pipeline([("pre", pre()), ("m", GradientBoostingClassifier(random_state=0))]).fit(Xtr2, ltr)

    with tempfile.TemporaryDirectory() as tmp:
        p_reg = os.path.join(tmp, "reg.joblib")
        p_clf = os.path.join(tmp, "clf.joblib")
        joblib.dump(reg, p_reg)
        joblib.dump(clf, p_clf)
        reg2 = joblib.load(p_reg)
        clf2 = joblib.load(p_clf)
    assert np.allclose(reg.predict(Xte), reg2.predict(Xte)), "regressor round-trip differs"
    assert (clf.predict(Xte2) == clf2.predict(Xte2)).all(), "classifier round-trip differs"
    proba = clf2.predict_proba(Xte2)
    assert proba.shape[1] == 3 and np.allclose(proba.sum(axis=1), 1.0)
    mae = mean_absolute_error(yte, reg2.predict(Xte))
    return f"scikit-learn {sklearn.__version__}: regressor+classifier trained, saved, reloaded identically (synthetic MAE {mae:.2f}, not a project result)"


def check_shap() -> str:
    import numpy as np
    import shap
    from sklearn.ensemble import RandomForestRegressor

    X, y = _synthetic_data(300)
    model = RandomForestRegressor(n_estimators=30, max_depth=6, random_state=0).fit(X.values, y.values)
    sample = X.values[:15]
    explainer = shap.TreeExplainer(model)
    values = np.asarray(explainer.shap_values(sample))
    base = float(np.ravel(explainer.expected_value)[0])
    recon = base + values.sum(axis=1)
    pred = model.predict(sample)
    err = float(np.max(np.abs(recon - pred)))
    assert values.shape == sample.shape, values.shape
    assert err < 1e-2, f"additivity error {err}"
    return f"shap {shap.__version__}: TreeExplainer ok, base+sum(shap)=prediction (max abs error {err:.2e})"


# ----------------------------------------------------------------- main
def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expect", default="3.14", help="expected Python major.minor")
    parser.add_argument("--json", default="", help="optional path to write the results as JSON")
    args = parser.parse_args()

    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    info = {
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "in_virtualenv": in_venv,
        "platform": platform.platform(),
        "smart_app_control": smart_app_control_state(),
    }
    for k, v in info.items():
        print(f"{k}: {v}")

    expected = tuple(int(x) for x in args.expect.split("."))
    version_ok = sys.version_info[: len(expected)] == expected
    record("python version", version_ok, f"expected {args.expect}, got {info['python']}")
    record("running inside a virtual environment", in_venv, sys.prefix)
    if not version_ok:
        _write(args.json, info)
        return 2

    for module, dist in STACK:
        run(f"import {module}", make_import_check(module, dist))
    run("numpy + scipy computation", check_numpy_scipy)
    run("pandas groupby", check_pandas)
    run("pydantic validation", check_pydantic)
    run("fastapi app via ASGI (no network)", check_fastapi)
    run("pymongo AsyncMongoClient construct/close", check_pymongo)
    run("scikit-learn train + joblib serialize/reload", check_sklearn_train_serialize)
    run("shap TreeExplainer smoke test", check_shap)

    failed = [r for r in RESULTS if not r["ok"]]
    blocked = [r for r in failed if r["category"] == "blocked_by_windows_policy"]
    print()
    print(f"SUMMARY: {len(RESULTS) - len(failed)} passed, {len(failed)} failed")
    if blocked:
        print("Some checks were blocked by a Windows application-control policy (Smart App Control).")
        print("Do not disable it. The WSL2/Docker fallback was stopped by decision; ML-dependent work is PENDING")
        print("until a safe way to run scikit-learn and SHAP is agreed. Non-ML development is not affected.")
    _write(args.json, info)
    return 0 if not failed else 1


def _write(path: str, info: dict) -> None:
    if not path:
        return
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"environment": info, "results": RESULTS}, fh, indent=2)


if __name__ == "__main__":
    sys.exit(main())
