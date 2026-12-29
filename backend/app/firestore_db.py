"""Cloud Firestore storage layer using the official Firestore REST API v1.

Uses pure-Python `google-auth` + `requests` (no native `grpcio` C-extension DLLs),
so it works cleanly even on Windows systems with Application Control policies.

All reads and writes go strictly through this trusted FastAPI server-side layer;
direct browser/client access is locked down by `firestore.rules`.

Includes an identical `InMemoryStore` implementation for fast unit/integration tests.
"""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any, Generator

from app.config import get_settings

FIRESTORE_SCOPE = "https://www.googleapis.com/auth/datastore"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    return _utcnow()


def _encode_value(val: Any) -> dict[str, Any]:
    if val is None:
        return {"nullValue": None}
    if isinstance(val, bool):
        return {"booleanValue": val}
    if isinstance(val, int):
        return {"integerValue": str(val)}
    if isinstance(val, float):
        return {"doubleValue": val}
    if isinstance(val, datetime):
        utc_dt = val if val.tzinfo else val.replace(tzinfo=timezone.utc)
        return {"timestampValue": utc_dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")}
    if isinstance(val, str):
        return {"stringValue": val}
    if isinstance(val, list):
        return {"arrayValue": {"values": [_encode_value(v) for v in val]}}
    if isinstance(val, dict):
        return {"mapValue": {"fields": {k: _encode_value(v) for k, v in val.items()}}}
    return {"stringValue": str(val)}


def _decode_value(fv: dict[str, Any]) -> Any:
    if "nullValue" in fv:
        return None
    if "booleanValue" in fv:
        return bool(fv["booleanValue"])
    if "integerValue" in fv:
        return int(fv["integerValue"])
    if "doubleValue" in fv:
        return float(fv["doubleValue"])
    if "timestampValue" in fv:
        return _as_utc(fv["timestampValue"])
    if "stringValue" in fv:
        return fv["stringValue"]
    if "arrayValue" in fv:
        return [_decode_value(v) for v in fv["arrayValue"].get("values", [])]
    if "mapValue" in fv:
        return {k: _decode_value(v) for k, v in fv["mapValue"].get("fields", {}).items()}
    return None


def _encode_fields(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {k: _encode_value(v) for k, v in data.items()}


def _decode_doc(doc: dict[str, Any]) -> dict[str, Any]:
    fields = doc.get("fields") or {}
    return {k: _decode_value(v) for k, v in fields.items()}


class Record(SimpleNamespace):
    """Lightweight attribute-accessible record returned by FirestoreStore."""


class FirestoreStore:
    """Server-side repository backed by Cloud Firestore REST API v1."""

    def __init__(self, *, session: Any, project_id: str, database_id: str) -> None:
        self._session = session
        self._project_id = project_id
        self._database_id = database_id
        self._doc_root = (
            f"projects/{project_id}/databases/{database_id}/documents"
        )
        self._base_url = f"https://firestore.googleapis.com/v1/{self._doc_root}"

    def _doc_url(self, collection: str, doc_id: str | int) -> str:
        return f"{self._base_url}/{collection}/{doc_id}"

    def _doc_name(self, collection: str, doc_id: str | int) -> str:
        return f"{self._doc_root}/{collection}/{doc_id}"

    def _check_resp(self, resp: Any, action: str) -> None:
        if resp.status_code >= 400:
            raise RuntimeError(
                f"Firestore {action} failed ({resp.status_code}): {resp.text[:300]}"
            )

    def _next_id(self, collection: str) -> int:
        """Atomically increment `_counters/{collection}.value` via Firestore commit transform."""
        url = f"https://firestore.googleapis.com/v1/projects/{self._project_id}/databases/{self._database_id}/documents:commit"
        body = {
            "writes": [
                {
                    "transform": {
                        "document": self._doc_name("_counters", collection),
                        "fieldTransforms": [
                            {
                                "fieldPath": "value",
                                "increment": {"integerValue": "1"},
                            }
                        ],
                    }
                }
            ]
        }
        resp = self._session.post(url, json=body, timeout=15)
        self._check_resp(resp, f"increment counter {collection}")
        results = resp.json().get("writeResults", [])
        if results and results[0].get("transformResults"):
            return int(_decode_value(results[0]["transformResults"][0]))
        snap = self._get_doc("_counters", collection)
        return int(snap["value"]) if snap and "value" in snap else 1

    def _get_doc(self, collection: str, doc_id: str | int) -> dict[str, Any] | None:
        resp = self._session.get(self._doc_url(collection, doc_id), timeout=15)
        if resp.status_code == 404:
            return None
        self._check_resp(resp, f"get {collection}/{doc_id}")
        return _decode_doc(resp.json())

    def _set_doc(self, collection: str, doc_id: str | int, data: dict[str, Any]) -> None:
        resp = self._session.patch(
            self._doc_url(collection, doc_id),
            json={"fields": _encode_fields(data)},
            timeout=15,
        )
        self._check_resp(resp, f"set {collection}/{doc_id}")

    def _update_doc(self, collection: str, doc_id: str | int, fields: dict[str, Any]) -> dict[str, Any]:
        params = [("updateMask.fieldPaths", k) for k in fields.keys()]
        resp = self._session.patch(
            self._doc_url(collection, doc_id),
            params=params,
            json={"fields": _encode_fields(fields)},
            timeout=15,
        )
        self._check_resp(resp, f"update {collection}/{doc_id}")
        return _decode_doc(resp.json())

    def _delete_doc(self, collection: str, doc_id: str | int) -> None:
        resp = self._session.delete(self._doc_url(collection, doc_id), timeout=15)
        if resp.status_code != 404:
            self._check_resp(resp, f"delete {collection}/{doc_id}")

    def _eq_docs(self, collection: str, field: str, value: Any) -> list[dict[str, Any]]:
        url = f"{self._base_url}:runQuery"
        body = {
            "structuredQuery": {
                "from": [{"collectionId": collection}],
                "where": {
                    "fieldFilter": {
                        "field": {"fieldPath": field},
                        "op": "EQUAL",
                        "value": _encode_value(value),
                    }
                },
            }
        }
        resp = self._session.post(url, json=body, timeout=15)
        self._check_resp(resp, f"query {collection}")
        rows: list[dict[str, Any]] = []
        for entry in resp.json():
            doc = entry.get("document")
            if doc:
                rows.append(_decode_doc(doc))
        return rows

    def _all_docs(self, collection: str) -> list[dict[str, Any]]:
        resp = self._session.get(f"{self._base_url}/{collection}", params={"pageSize": 500}, timeout=15)
        if resp.status_code == 404:
            return []
        self._check_resp(resp, f"list {collection}")
        return [_decode_doc(doc) for doc in resp.json().get("documents", [])]

    # ------------------------------------------------------------------ Users
    def get_user(self, user_id: int) -> Record | None:
        d = self._get_doc("users", user_id)
        return Record(**d) if d else None

    def get_user_by_email(self, email: str) -> Record | None:
        rows = self._eq_docs("users", "email", email)
        return Record(**rows[0]) if rows else None

    def create_user(self, *, name: str, email: str, password_hash: str) -> Record:
        uid = self._next_id("users")
        data = {
            "id": uid,
            "name": name,
            "email": email,
            "password_hash": password_hash,
            "created_at": _utcnow(),
        }
        self._set_doc("users", uid, data)
        return Record(**data)

    # --------------------------------------------------------------- Sessions
    def create_session(self, *, token: str, user_id: int, expires_at: datetime) -> Record:
        data = {
            "token": token,
            "user_id": user_id,
            "created_at": _utcnow(),
            "expires_at": _as_utc(expires_at),
        }
        self._set_doc("user_sessions", token, data)
        return Record(**data)

    def get_session(self, token: str) -> Record | None:
        d = self._get_doc("user_sessions", token)
        if not d:
            return None
        d["expires_at"] = _as_utc(d.get("expires_at"))
        return Record(**d)

    def delete_session(self, token: str) -> None:
        self._delete_doc("user_sessions", token)

    # --------------------------------------------------------------- Students
    def create_student(
        self,
        *,
        user_id: int | None,
        name: str,
        stream: str,
        course: str,
        branch: str,
        year: str,
        target_role: str,
    ) -> Record:
        sid = self._next_id("students")
        data = {
            "id": sid,
            "user_id": user_id,
            "name": name,
            "stream": stream,
            "course": course,
            "branch": branch,
            "year": year,
            "target_role": target_role,
        }
        self._set_doc("students", sid, data)
        return Record(**data)

    def get_student(self, student_id: int) -> Record | None:
        d = self._get_doc("students", student_id)
        return Record(**d) if d else None

    def update_student(self, student_id: int, **fields: Any) -> Record:
        d = self._update_doc("students", student_id, fields)
        return Record(**d)

    def list_students(self, *, user_id: int | None = None) -> list[Record]:
        rows = self._eq_docs("students", "user_id", user_id) if user_id is not None else self._all_docs("students")
        rows.sort(key=lambda r: int(r.get("id", 0)), reverse=True)
        return [Record(**r) for r in rows]

    # ---------------------------------------------------------------- Resumes
    def create_resume(self, *, student_id: int, extracted_json: str, score: int) -> Record:
        rid = self._next_id("resumes")
        data = {
            "id": rid,
            "student_id": student_id,
            "extracted_json": extracted_json,
            "score": int(score),
        }
        self._set_doc("resumes", rid, data)
        return Record(**data)

    def get_latest_resume(self, student_id: int) -> Record | None:
        rows = self._eq_docs("resumes", "student_id", student_id)
        if not rows:
            return None
        rows.sort(key=lambda r: int(r.get("id", 0)), reverse=True)
        return Record(**rows[0])

    def update_resume_extracted_json(self, resume_id: int, extracted_json: str) -> None:
        self._update_doc("resumes", resume_id, {"extracted_json": extracted_json})

    # --------------------------------------------------------------- Roadmaps
    def replace_roadmaps(self, student_id: int, items: list[dict[str, Any]]) -> list[Record]:
        for doc in self._eq_docs("roadmaps", "student_id", student_id):
            self._delete_doc("roadmaps", doc["id"])

        created: list[Record] = []
        for item in items:
            rid = self._next_id("roadmaps")
            data = {
                "id": rid,
                "student_id": student_id,
                "week": int(item["week"]),
                "topic": item["topic"],
                "status": item.get("status", "todo"),
                "milestone": item.get("milestone", ""),
                "resources_json": item.get("resources_json", "[]"),
            }
            self._set_doc("roadmaps", rid, data)
            created.append(Record(**data))
        created.sort(key=lambda r: r.week)
        return created

    def list_roadmaps(self, student_id: int) -> list[Record]:
        rows = self._eq_docs("roadmaps", "student_id", student_id)
        rows.sort(key=lambda r: int(r.get("week", 0)))
        return [Record(**r) for r in rows]

    def get_roadmap(self, roadmap_id: int) -> Record | None:
        d = self._get_doc("roadmaps", roadmap_id)
        return Record(**d) if d else None

    def update_roadmap_status(self, roadmap_id: int, status: str) -> Record:
        d = self._update_doc("roadmaps", roadmap_id, {"status": status})
        return Record(**d)

    # ---------------------------------------------------------- Quiz Attempts
    def create_quiz_attempt(
        self,
        *,
        student_id: int,
        target_role: str,
        questions_json: str,
    ) -> Record:
        aid = self._next_id("quiz_attempts")
        data = {
            "id": aid,
            "student_id": student_id,
            "target_role": target_role,
            "questions_json": questions_json,
            "answers_json": "[]",
            "score": 0,
            "total": 0,
            "weak_skills_json": "[]",
            "created_at": _utcnow(),
        }
        self._set_doc("quiz_attempts", aid, data)
        return Record(**data)

    def get_quiz_attempt(self, attempt_id: int) -> Record | None:
        d = self._get_doc("quiz_attempts", attempt_id)
        if not d:
            return None
        d["created_at"] = _as_utc(d.get("created_at"))
        return Record(**d)

    def update_quiz_attempt(self, attempt_id: int, **fields: Any) -> Record:
        d = self._update_doc("quiz_attempts", attempt_id, fields)
        d["created_at"] = _as_utc(d.get("created_at"))
        return Record(**d)

    def list_quiz_attempts(
        self, student_id: int, *, completed_only: bool = False, descending: bool = False
    ) -> list[Record]:
        rows = self._eq_docs("quiz_attempts", "student_id", student_id)
        if completed_only:
            rows = [r for r in rows if int(r.get("total", 0)) > 0]
        rows.sort(key=lambda r: int(r.get("id", 0)), reverse=descending)
        out: list[Record] = []
        for r in rows:
            r["created_at"] = _as_utc(r.get("created_at"))
            out.append(Record(**r))
        return out

    # ---------------------------------------------------------- Chat Messages
    def create_chat_message(self, *, student_id: int, role: str, content: str) -> Record:
        mid = self._next_id("chat_messages")
        data = {
            "id": mid,
            "student_id": student_id,
            "role": role,
            "content": content,
            "created_at": _utcnow(),
        }
        self._set_doc("chat_messages", mid, data)
        return Record(**data)

    def list_chat_messages(self, student_id: int) -> list[Record]:
        rows = self._eq_docs("chat_messages", "student_id", student_id)
        rows.sort(key=lambda r: int(r.get("id", 0)))
        out: list[Record] = []
        for r in rows:
            r["created_at"] = _as_utc(r.get("created_at"))
            out.append(Record(**r))
        return out

    def delete_chat_message(self, message_id: int) -> None:
        self._delete_doc("chat_messages", message_id)


class InMemoryStore:
    """In-memory drop-in matching FirestoreStore API for unit & integration tests."""

    def __init__(self) -> None:
        self._counters: dict[str, int] = {}
        self._cols: dict[str, dict[str, dict[str, Any]]] = {
            "users": {},
            "user_sessions": {},
            "students": {},
            "resumes": {},
            "roadmaps": {},
            "quiz_attempts": {},
            "chat_messages": {},
        }

    def _next_id(self, col: str) -> int:
        val = self._counters.get(col, 0) + 1
        self._counters[col] = val
        return val

    def get_user(self, user_id: int) -> Record | None:
        d = self._cols["users"].get(str(user_id))
        return Record(**d) if d else None

    def get_user_by_email(self, email: str) -> Record | None:
        for d in self._cols["users"].values():
            if d["email"] == email:
                return Record(**d)
        return None

    def create_user(self, *, name: str, email: str, password_hash: str) -> Record:
        uid = self._next_id("users")
        d = {"id": uid, "name": name, "email": email, "password_hash": password_hash, "created_at": _utcnow()}
        self._cols["users"][str(uid)] = d
        return Record(**d)

    def create_session(self, *, token: str, user_id: int, expires_at: datetime) -> Record:
        d = {"token": token, "user_id": user_id, "created_at": _utcnow(), "expires_at": _as_utc(expires_at)}
        self._cols["user_sessions"][token] = d
        return Record(**d)

    def get_session(self, token: str) -> Record | None:
        d = self._cols["user_sessions"].get(token)
        return Record(**d) if d else None

    def delete_session(self, token: str) -> None:
        self._cols["user_sessions"].pop(token, None)

    def create_student(self, *, user_id: int | None, name: str, stream: str, course: str, branch: str, year: str, target_role: str) -> Record:
        sid = self._next_id("students")
        d = {"id": sid, "user_id": user_id, "name": name, "stream": stream, "course": course, "branch": branch, "year": year, "target_role": target_role}
        self._cols["students"][str(sid)] = d
        return Record(**d)

    def get_student(self, student_id: int) -> Record | None:
        d = self._cols["students"].get(str(student_id))
        return Record(**d) if d else None

    def update_student(self, student_id: int, **fields: Any) -> Record:
        d = self._cols["students"][str(student_id)]
        d.update(fields)
        return Record(**d)

    def list_students(self, *, user_id: int | None = None) -> list[Record]:
        rows = list(self._cols["students"].values())
        if user_id is not None:
            rows = [r for r in rows if r.get("user_id") == user_id]
        rows.sort(key=lambda r: int(r["id"]), reverse=True)
        return [Record(**r) for r in rows]

    def create_resume(self, *, student_id: int, extracted_json: str, score: int) -> Record:
        rid = self._next_id("resumes")
        d = {"id": rid, "student_id": student_id, "extracted_json": extracted_json, "score": int(score)}
        self._cols["resumes"][str(rid)] = d
        return Record(**d)

    def get_latest_resume(self, student_id: int) -> Record | None:
        rows = [r for r in self._cols["resumes"].values() if r["student_id"] == student_id]
        if not rows:
            return None
        rows.sort(key=lambda r: int(r["id"]), reverse=True)
        return Record(**rows[0])

    def update_resume_extracted_json(self, resume_id: int, extracted_json: str) -> None:
        self._cols["resumes"][str(resume_id)]["extracted_json"] = extracted_json

    def replace_roadmaps(self, student_id: int, items: list[dict[str, Any]]) -> list[Record]:
        self._cols["roadmaps"] = {k: v for k, v in self._cols["roadmaps"].items() if v["student_id"] != student_id}
        out: list[Record] = []
        for item in items:
            rid = self._next_id("roadmaps")
            d = {"id": rid, "student_id": student_id, "week": int(item["week"]), "topic": item["topic"], "status": item.get("status", "todo"), "milestone": item.get("milestone", ""), "resources_json": item.get("resources_json", "[]")}
            self._cols["roadmaps"][str(rid)] = d
            out.append(Record(**d))
        out.sort(key=lambda r: r.week)
        return out

    def list_roadmaps(self, student_id: int) -> list[Record]:
        rows = [r for r in self._cols["roadmaps"].values() if r["student_id"] == student_id]
        rows.sort(key=lambda r: int(r["week"]))
        return [Record(**r) for r in rows]

    def get_roadmap(self, roadmap_id: int) -> Record | None:
        d = self._cols["roadmaps"].get(str(roadmap_id))
        return Record(**d) if d else None

    def update_roadmap_status(self, roadmap_id: int, status: str) -> Record:
        d = self._cols["roadmaps"][str(roadmap_id)]
        d["status"] = status
        return Record(**d)

    def create_quiz_attempt(self, *, student_id: int, target_role: str, questions_json: str) -> Record:
        aid = self._next_id("quiz_attempts")
        d = {"id": aid, "student_id": student_id, "target_role": target_role, "questions_json": questions_json, "answers_json": "[]", "score": 0, "total": 0, "weak_skills_json": "[]", "created_at": _utcnow()}
        self._cols["quiz_attempts"][str(aid)] = d
        return Record(**d)

    def get_quiz_attempt(self, attempt_id: int) -> Record | None:
        d = self._cols["quiz_attempts"].get(str(attempt_id))
        return Record(**d) if d else None

    def update_quiz_attempt(self, attempt_id: int, **fields: Any) -> Record:
        d = self._cols["quiz_attempts"][str(attempt_id)]
        d.update(fields)
        return Record(**d)

    def list_quiz_attempts(self, student_id: int, *, completed_only: bool = False, descending: bool = False) -> list[Record]:
        rows = [r for r in self._cols["quiz_attempts"].values() if r["student_id"] == student_id]
        if completed_only:
            rows = [r for r in rows if int(r.get("total", 0)) > 0]
        rows.sort(key=lambda r: int(r["id"]), reverse=descending)
        return [Record(**r) for r in rows]

    def create_chat_message(self, *, student_id: int, role: str, content: str) -> Record:
        mid = self._next_id("chat_messages")
        d = {"id": mid, "student_id": student_id, "role": role, "content": content, "created_at": _utcnow()}
        self._cols["chat_messages"][str(mid)] = d
        return Record(**d)

    def list_chat_messages(self, student_id: int) -> list[Record]:
        rows = [r for r in self._cols["chat_messages"].values() if r["student_id"] == student_id]
        rows.sort(key=lambda r: int(r["id"]))
        return [Record(**r) for r in rows]

    def delete_chat_message(self, message_id: int) -> None:
        self._cols["chat_messages"].pop(str(message_id), None)


_cached_store: FirestoreStore | None = None


def _normalize_pem_key(pk: str) -> str:
    """Restore valid PEM line breaks if newlines were escaped or flattened to spaces."""
    key = pk.replace("\\r\\n", "\n").replace("\\n", "\n").replace("\r\n", "\n").strip()
    begin = "-----BEGIN PRIVATE KEY-----"
    end = "-----END PRIVATE KEY-----"
    if begin in key and end in key:
        body = key.split(begin, 1)[1].split(end, 1)[0]
        compact = "".join(body.split())
        lines = [compact[i : i + 64] for i in range(0, len(compact), 64)]
        return f"{begin}\n" + "\n".join(lines) + f"\n{end}\n"
    return key


def _parse_service_account_json(raw: str) -> dict[str, Any]:
    """Parse FIREBASE_SERVICE_ACCOUNT_JSON robustly without logging any secret data."""
    import json

    cleaned = raw.strip().lstrip("\ufeff")
    candidates = [cleaned]
    if not cleaned.startswith("{") and '"type"' in cleaned[:20]:
        body = cleaned.strip().rstrip(",")
        if not body.endswith("}"):
            candidates.append("{" + body + "}")
        else:
            candidates.append("{" + body)
    if cleaned.startswith('"') and cleaned.endswith('"'):
        candidates.append(cleaned[1:-1])

    last_err: Exception | None = None
    for cand in candidates:
        for strict in (True, False):
            try:
                parsed = json.loads(cand, strict=strict)
                if isinstance(parsed, str):
                    parsed = json.loads(parsed, strict=False)
                if isinstance(parsed, dict):
                    pk = parsed.get("private_key")
                    if isinstance(pk, str):
                        parsed["private_key"] = _normalize_pem_key(pk)
                    return parsed
            except Exception as exc:
                last_err = exc

    meta = (
        f"len={len(cleaned)}, starts_brace={cleaned.startswith('{')}, "
        f"ends_brace={cleaned.endswith('}')}, has_type={'"type"' in cleaned[:40]}"
    )
    raise ValueError(f"Invalid FIREBASE_SERVICE_ACCOUNT_JSON ({meta}): {last_err}")


def init_firestore_store() -> FirestoreStore:
    """Lazily initialize the pure-Python Cloud Firestore REST client."""
    global _cached_store
    if _cached_store is not None:
        return _cached_store

    import google.auth
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account

    settings = get_settings()
    raw_sa_json = settings.firebase_service_account_json.strip()
    creds_path = settings.resolved_credentials_path
    if raw_sa_json:
        info = _parse_service_account_json(raw_sa_json)
        credentials = service_account.Credentials.from_service_account_info(
            info,
            scopes=[FIRESTORE_SCOPE],
        )
    elif creds_path is not None:
        if not creds_path.exists():
            raise RuntimeError(
                f"GOOGLE_APPLICATION_CREDENTIALS file not found: {creds_path}"
            )
        credentials = service_account.Credentials.from_service_account_file(
            str(creds_path),
            scopes=[FIRESTORE_SCOPE],
        )
    else:
        credentials, _ = google.auth.default(scopes=[FIRESTORE_SCOPE])

    session = AuthorizedSession(credentials)
    _cached_store = FirestoreStore(
        session=session,
        project_id=settings.firebase_project_id,
        database_id=settings.firestore_database_id,
    )
    return _cached_store


def get_store() -> Generator[Any, None, None]:
    """FastAPI dependency returning the Cloud Firestore store."""
    from fastapi import HTTPException

    try:
        store = init_firestore_store()
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                "Cloud Firestore credentials are not configured yet. "
                "Download a Firebase Service Account JSON key into `serviceAccountKey.json` "
                "and set GOOGLE_APPLICATION_CREDENTIALS=serviceAccountKey.json in `.env`, "
                f"then restart the backend. ({exc})"
            ),
        ) from exc
    yield store
