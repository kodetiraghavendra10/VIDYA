"""Authentication tests: register, duplicate rejection, login, session, logout, scoping."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.firestore_db import InMemoryStore, get_store  # noqa: E402
from app.main import app  # noqa: E402


def _make_client():
    store = InMemoryStore()
    app.dependency_overrides[get_store] = lambda: store
    return TestClient(app)


def test_register_login_me_scoping_and_logout():
    client = _make_client()
    try:
        assert client.get("/api/auth/me").status_code == 401

        reg1 = client.post(
            "/api/auth/register",
            json={"name": "Priya Nair", "email": "Priya@Example.edu", "password": "secretPassword1"},
        )
        assert reg1.status_code == 200
        tok1 = reg1.json()["token"]
        assert reg1.json()["user"]["email"] == "priya@example.edu"

        dup = client.post(
            "/api/auth/register",
            json={"name": "Priya Duplicate", "email": "priya@example.edu", "password": "otherPassword"},
        )
        assert dup.status_code == 409

        bad = client.post(
            "/api/auth/login",
            json={"email": "priya@example.edu", "password": "wrongPassword"},
        )
        assert bad.status_code == 401

        log1 = client.post(
            "/api/auth/login",
            json={"email": "priya@example.edu", "password": "secretPassword1"},
        )
        assert log1.status_code == 200
        h1 = {"Authorization": f"Bearer {log1.json()['token']}"}
        me1 = client.get("/api/auth/me", headers=h1)
        assert me1.status_code == 200
        assert me1.json()["name"] == "Priya Nair"

        reg2 = client.post(
            "/api/auth/register",
            json={"name": "Arjun Rao", "email": "arjun@example.edu", "password": "password456"},
        )
        h2 = {"Authorization": f"Bearer {reg2.json()['token']}"}

        s1 = client.post(
            "/api/students",
            json={
                "name": "Priya Profile",
                "stream": "Pharmacy",
                "course": "B.Pharm",
                "branch": "B.Pharm",
                "year": "4th Year",
                "target_role": "Pharmacovigilance",
            },
            headers=h1,
        )
        assert s1.status_code == 200

        list1 = client.get("/api/students", headers=h1).json()
        list2 = client.get("/api/students", headers=h2).json()
        assert len(list1) == 1 and list1[0]["name"] == "Priya Profile"
        assert len(list2) == 0

        out = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {tok1}"})
        assert out.status_code == 200
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok1}"}).status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_root_health_cors_and_password_validation():
    client = _make_client()
    try:
        root = client.get("/")
        assert root.status_code == 200
        assert root.json()["status"] == "ok"

        health = client.get("/api/health")
        assert health.status_code == 200
        assert "firestore_credentials_configured" in health.json()

        preflight = client.options(
            "/api/auth/login",
            headers={
                "Origin": "https://funny-axolotl-e3bcd4.netlify.app",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type,Authorization",
            },
        )
        assert preflight.status_code == 200
        assert (
            preflight.headers.get("access-control-allow-origin")
            == "https://funny-axolotl-e3bcd4.netlify.app"
        )

        short_pw = client.post(
            "/api/auth/register",
            json={"name": "Test User", "email": "short@example.edu", "password": "123"},
        )
        assert short_pw.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_parse_service_account_json_recovers_missing_braces():
    from app.firestore_db import _parse_service_account_json

    fragment = '"type": "service_account", "project_id": "demo", "private_key": "line1\\\\nline2"'
    parsed = _parse_service_account_json(fragment)
    assert parsed["type"] == "service_account"
    assert parsed["project_id"] == "demo"
    assert parsed["private_key"] == "line1\nline2"

    normal = '{"type": "service_account", "project_id": "demo"}'
    assert _parse_service_account_json(normal)["project_id"] == "demo"
