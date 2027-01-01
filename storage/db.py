"""Privacy-first analytics storage layer.

Stores ONLY non-sensitive, anonymized telemetry & empirical validation votes
(never names, exact birth dates, exact birth times, or emails).

Supports:
  - SQLite (default local dev: storage/analytics.db)
  - Firestore (when STORAGE_BACKEND=firestore on GCP Cloud Run)
"""
import datetime
import json
import os
import secrets
import sqlite3
import threading
import uuid
from typing import Any, Dict, List, Optional

_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _generate_sync_code() -> str:
    p1 = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(4))
    p2 = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(4))
    return f"JLAB-{p1}-{p2}"


def _normalize_sync_code(code: str) -> str:
    raw = "".join(ch for ch in (code or "").upper() if ch.isalnum())
    if raw.startswith("JLAB"):
        raw = raw[4:]
    if len(raw) == 8:
        return f"JLAB-{raw[:4]}-{raw[4:]}"
    return (code or "").strip().upper()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DB_PATH = os.environ.get("SQLITE_PATH", os.path.join(ROOT, "storage", "analytics.db"))
STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "sqlite").lower()
REQUIRE_CHAT_LOGIN = os.environ.get("REQUIRE_CHAT_LOGIN", "false").lower() == "true"

VERDICT_SCORES = {
    "spot_on": 1.0,
    "partial": 0.5,
    "bullshit": 0.0,
}


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def birth_decade_from_dob(dob: str) -> str:
    try:
        year = int(dob.split("-")[0])
        decade = (year // 10) * 10
        return f"{decade}s"
    except Exception:
        return "unknown"


class SQLiteStore:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self):
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS analytics_sessions (
                    session_id TEXT PRIMARY KEY,
                    birth_decade TEXT NOT NULL,
                    birth_region TEXT NOT NULL,
                    lagna_rasi TEXT NOT NULL,
                    moon_rasi TEXT NOT NULL,
                    moon_nakshatra TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS claim_feedback (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    rule_id TEXT NOT NULL,
                    rule_title TEXT NOT NULL,
                    rule_source TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    claim_type TEXT NOT NULL,
                    is_real_chart INTEGER NOT NULL,
                    source_mode TEXT NOT NULL,
                    verdict TEXT NOT NULL,
                    weight REAL NOT NULL,
                    minute_sensitive INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_claim_feedback_rule
                    ON claim_feedback (rule_id, is_real_chart);
                CREATE INDEX IF NOT EXISTS idx_claim_feedback_domain
                    ON claim_feedback (domain, is_real_chart);

                CREATE TABLE IF NOT EXISTS blind_test_pending (
                    test_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS blind_test_runs (
                    id TEXT PRIMARY KEY,
                    test_id TEXT UNIQUE NOT NULL,
                    session_id TEXT NOT NULL,
                    real_score_pct REAL NOT NULL,
                    decoy_score_pct REAL NOT NULL,
                    lift_pct REAL NOT NULL,
                    real_count INTEGER NOT NULL,
                    decoy_count INTEGER NOT NULL,
                    decoy_shift_desc TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS what_if_events (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    shift_type TEXT NOT NULL,
                    time_delta_mins INTEGER NOT NULL,
                    date_delta_days INTEGER NOT NULL,
                    place_from TEXT NOT NULL,
                    place_to TEXT NOT NULL,
                    lagna_changed INTEGER NOT NULL,
                    yogas_changed INTEGER NOT NULL,
                    claims_changed INTEGER NOT NULL,
                    preferred_alternate TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS match_feedback (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    guna_score REAL NOT NULL,
                    porutham_score INTEGER NOT NULL,
                    dosha_status TEXT NOT NULL,
                    verdict_predicted TEXT NOT NULL,
                    actual_outcome TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS session_links (
                    session_id TEXT PRIMARY KEY,
                    sync_code TEXT UNIQUE NOT NULL,
                    display_handle TEXT DEFAULT '',
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS user_accounts (
                    email TEXT PRIMARY KEY,
                    password_hash TEXT DEFAULT '',
                    display_name TEXT DEFAULT '',
                    session_id TEXT NOT NULL,
                    auth_provider TEXT DEFAULT 'email',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS app_config (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chat_usage (
                    session_id TEXT PRIMARY KEY,
                    message_count INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL
                );
                """
            )
            # Safe migration for existing local SQLite DBs created before password_hash existed
            cols = [r["name"] for r in conn.execute("PRAGMA table_info(user_accounts)").fetchall()]
            if "password_hash" not in cols:
                conn.execute("ALTER TABLE user_accounts ADD COLUMN password_hash TEXT DEFAULT ''")

    def upsert_session(
        self,
        session_id: str,
        birth_decade: str,
        birth_region: str,
        lagna_rasi: str,
        moon_rasi: str,
        moon_nakshatra: str,
    ):
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO analytics_sessions
                    (session_id, birth_decade, birth_region, lagna_rasi, moon_rasi, moon_nakshatra, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    birth_decade=excluded.birth_decade,
                    birth_region=excluded.birth_region,
                    lagna_rasi=excluded.lagna_rasi,
                    moon_rasi=excluded.moon_rasi,
                    moon_nakshatra=excluded.moon_nakshatra
                """,
                (session_id, birth_decade, birth_region, lagna_rasi, moon_rasi, moon_nakshatra, _now_iso()),
            )

    def record_claim_feedback(self, item: Dict[str, Any]) -> str:
        fid = str(uuid.uuid4())
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO claim_feedback (
                    id, session_id, rule_id, rule_title, rule_source, domain,
                    claim_type, is_real_chart, source_mode, verdict, weight,
                    minute_sensitive, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    fid,
                    item["session_id"],
                    item["rule_id"],
                    item.get("rule_title", item["rule_id"]),
                    item.get("rule_source", "Classical Jyotish"),
                    item.get("domain", "general"),
                    item.get("claim_type", "rule"),
                    1 if item.get("is_real_chart", True) else 0,
                    item.get("source_mode", "my_chart"),
                    item["verdict"],
                    float(item.get("weight", 0.7)),
                    1 if item.get("minute_sensitive", False) else 0,
                    _now_iso(),
                ),
            )
        return fid

    def save_pending_blind_test(self, test_id: str, session_id: str, payload: Dict[str, Any]):
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO blind_test_pending (test_id, session_id, payload_json, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (test_id, session_id, json.dumps(payload), _now_iso()),
            )

    def pop_pending_blind_test(self, test_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM blind_test_pending WHERE test_id = ?",
                (test_id,),
            ).fetchone()
            if not row:
                return None
            conn.execute("DELETE FROM blind_test_pending WHERE test_id = ?", (test_id,))
            return json.loads(row["payload_json"])

    def record_blind_test_run(self, run: Dict[str, Any]) -> str:
        rid = str(uuid.uuid4())
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO blind_test_runs (
                    id, test_id, session_id, real_score_pct, decoy_score_pct,
                    lift_pct, real_count, decoy_count, decoy_shift_desc, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rid,
                    run["test_id"],
                    run["session_id"],
                    float(run["real_score_pct"]),
                    float(run["decoy_score_pct"]),
                    float(run["lift_pct"]),
                    int(run["real_count"]),
                    int(run["decoy_count"]),
                    run.get("decoy_shift_desc", ""),
                    _now_iso(),
                ),
            )
        return rid

    def record_what_if_event(self, ev: Dict[str, Any]) -> str:
        eid = str(uuid.uuid4())
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO what_if_events (
                    id, session_id, shift_type, time_delta_mins, date_delta_days,
                    place_from, place_to, lagna_changed, yogas_changed,
                    claims_changed, preferred_alternate, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    eid,
                    ev["session_id"],
                    ev.get("shift_type", "combined"),
                    int(ev.get("time_delta_mins", 0)),
                    int(ev.get("date_delta_days", 0)),
                    ev.get("place_from", ""),
                    ev.get("place_to", ""),
                    1 if ev.get("lagna_changed") else 0,
                    int(ev.get("yogas_changed", 0)),
                    int(ev.get("claims_changed", 0)),
                    ev.get("preferred_alternate"),
                    _now_iso(),
                ),
            )
        return eid

    def record_match_feedback(self, item: Dict[str, Any]) -> str:
        mid = str(uuid.uuid4())
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO match_feedback (
                    id, session_id, guna_score, porutham_score, dosha_status,
                    verdict_predicted, actual_outcome, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mid,
                    item["session_id"],
                    float(item["guna_score"]),
                    int(item["porutham_score"]),
                    item["dosha_status"],
                    item["verdict_predicted"],
                    item["actual_outcome"],
                    _now_iso(),
                ),
            )
        return mid

    def ensure_session_code(
        self, session_id: str, display_handle: Optional[str] = None
    ) -> Dict[str, str]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT session_id, sync_code, display_handle FROM session_links WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            if row:
                if display_handle is not None:
                    conn.execute(
                        "UPDATE session_links SET display_handle = ?, updated_at = ? WHERE session_id = ?",
                        (display_handle.strip()[:40], _now_iso(), session_id),
                    )
                    return {
                        "session_id": row["session_id"],
                        "sync_code": row["sync_code"],
                        "display_handle": display_handle.strip()[:40],
                    }
                return dict(row)

            code = _generate_sync_code()
            handle = (display_handle or "").strip()[:40]
            conn.execute(
                "INSERT INTO session_links (session_id, sync_code, display_handle, updated_at) VALUES (?, ?, ?, ?)",
                (session_id, code, handle, _now_iso()),
            )
            return {"session_id": session_id, "sync_code": code, "display_handle": handle}

    def resolve_sync_code(self, sync_code: str) -> Optional[Dict[str, str]]:
        norm = _normalize_sync_code(sync_code)
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT session_id, sync_code, display_handle FROM session_links WHERE sync_code = ?",
                (norm,),
            ).fetchone()
            return dict(row) if row else None

    def get_session_history(self, session_id: str) -> Dict[str, Any]:
        meta = self.ensure_session_code(session_id)
        with self._lock, self._connect() as conn:
            feedback_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM claim_feedback WHERE session_id = ? ORDER BY created_at ASC",
                    (session_id,),
                ).fetchall()
            ]
            blind_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM blind_test_runs WHERE session_id = ? ORDER BY created_at DESC LIMIT 20",
                    (session_id,),
                ).fetchall()
            ]
            what_if_count = conn.execute(
                "SELECT COUNT(*) FROM what_if_events WHERE session_id = ?",
                (session_id,),
            ).fetchone()[0]
        return _format_session_history(meta, feedback_rows, blind_rows, what_if_count)

    def get_chat_quota(self, session_id: str, guest_limit: int = 3, auth_limit: int = 20) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            u_row = conn.execute(
                "SELECT message_count FROM chat_usage WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            used = int(u_row["message_count"]) if u_row else 0
            acc = conn.execute(
                "SELECT email, display_name, auth_provider FROM user_accounts WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        is_auth = acc is not None
        gate_on = os.environ.get("REQUIRE_CHAT_LOGIN", "false").lower() == "true"
        limit = auth_limit if (is_auth or not gate_on) else guest_limit
        return {
            "used": used,
            "limit": limit,
            "remaining": max(0, limit - used),
            "is_authenticated": is_auth,
            "login_gate_enabled": gate_on,
            "requires_login": gate_on and (not is_auth) and (used >= guest_limit),
            "user": dict(acc) if acc else None,
        }

    def increment_chat_usage(self, session_id: str) -> int:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO chat_usage (session_id, message_count, updated_at)
                VALUES (?, 1, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    message_count = chat_usage.message_count + 1,
                    updated_at = excluded.updated_at
                """,
                (session_id, _now_iso()),
            )
            row = conn.execute(
                "SELECT message_count FROM chat_usage WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            return int(row["message_count"])

    def get_or_create_signing_secret(self) -> str:
        env_secret = os.environ.get("AUTH_SECRET", "").strip()
        if env_secret:
            return env_secret
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM app_config WHERE key = 'auth_signing_secret'"
            ).fetchone()
            if row:
                return row["value"]
            val = secrets.token_urlsafe(32)
            conn.execute(
                "INSERT INTO app_config (key, value) VALUES ('auth_signing_secret', ?)",
                (val,),
            )
            return val

    def register_account(
        self, session_id: str, email: str, password_hash: str, display_name: str = ""
    ) -> Optional[Dict[str, Any]]:
        norm_email = email.strip().lower()
        clean_name = display_name.strip()[:40] or norm_email.split("@")[0]
        with self._lock, self._connect() as conn:
            existing = conn.execute(
                "SELECT email, password_hash FROM user_accounts WHERE email = ?",
                (norm_email,),
            ).fetchone()
            if existing and existing["password_hash"]:
                return None
            if existing:
                conn.execute(
                    "UPDATE user_accounts SET password_hash = ?, display_name = ? WHERE email = ?",
                    (password_hash, clean_name, norm_email),
                )
                target_sid = conn.execute(
                    "SELECT session_id FROM user_accounts WHERE email = ?", (norm_email,)
                ).fetchone()["session_id"]
            else:
                target_sid = session_id
                conn.execute(
                    """
                    INSERT INTO user_accounts (email, password_hash, display_name, session_id, auth_provider, created_at)
                    VALUES (?, ?, ?, ?, 'password', ?)
                    """,
                    (norm_email, password_hash, clean_name, target_sid, _now_iso()),
                )
        meta = self.ensure_session_code(target_sid, display_handle=clean_name)
        quota = self.get_chat_quota(target_sid)
        return {
            "session_id": target_sid,
            "sync_code": meta["sync_code"],
            "user": {"email": norm_email, "display_name": clean_name, "auth_provider": "password"},
            "quota": quota,
        }

    def get_account_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        norm_email = email.strip().lower()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT email, password_hash, display_name, session_id, auth_provider FROM user_accounts WHERE email = ?",
                (norm_email,),
            ).fetchone()
            return dict(row) if row else None

    def login_or_register_account(
        self, session_id: str, email: str, display_name: str = "", auth_provider: str = "email"
    ) -> Dict[str, Any]:
        norm_email = email.strip().lower()
        clean_name = display_name.strip()[:40] or norm_email.split("@")[0]
        with self._lock, self._connect() as conn:
            existing = conn.execute(
                "SELECT email, display_name, session_id, auth_provider FROM user_accounts WHERE email = ?",
                (norm_email,),
            ).fetchone()
            if existing:
                target_sid = existing["session_id"]
                if display_name.strip():
                    conn.execute(
                        "UPDATE user_accounts SET display_name = ? WHERE email = ?",
                        (clean_name, norm_email),
                    )
                else:
                    clean_name = existing["display_name"] or clean_name
            else:
                target_sid = session_id
                conn.execute(
                    """
                    INSERT INTO user_accounts (email, display_name, session_id, auth_provider, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (norm_email, clean_name, target_sid, auth_provider, _now_iso()),
                )
        meta = self.ensure_session_code(target_sid, display_handle=clean_name)
        quota = self.get_chat_quota(target_sid)
        return {
            "session_id": target_sid,
            "sync_code": meta["sync_code"],
            "user": {"email": norm_email, "display_name": clean_name, "auth_provider": auth_provider},
            "quota": quota,
        }

    def get_evidence_summary(self) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            total_sessions = conn.execute("SELECT COUNT(*) FROM analytics_sessions").fetchone()[0]
            feedback_rows = conn.execute("SELECT * FROM claim_feedback").fetchall()
            blind_rows = conn.execute("SELECT * FROM blind_test_runs").fetchall()
            what_if_rows = conn.execute("SELECT * FROM what_if_events").fetchall()
            match_rows = conn.execute("SELECT * FROM match_feedback").fetchall()

        return _aggregate_evidence(
            total_sessions=total_sessions,
            feedback_rows=[dict(r) for r in feedback_rows],
            blind_rows=[dict(r) for r in blind_rows],
            what_if_rows=[dict(r) for r in what_if_rows],
            match_rows=[dict(r) for r in match_rows],
            backend="sqlite",
        )


class FirestoreStore:
    """GCP Firestore adapter for stateless, autoscaling Cloud Run deployments."""

    def __init__(self):
        from google.cloud import firestore  # type: ignore

        db_id = os.environ.get("FIRESTORE_DATABASE_ID", "(default)")
        self.db = firestore.Client(database=db_id)

    def upsert_session(
        self,
        session_id: str,
        birth_decade: str,
        birth_region: str,
        lagna_rasi: str,
        moon_rasi: str,
        moon_nakshatra: str,
    ):
        self.db.collection("analytics_sessions").document(session_id).set(
            {
                "session_id": session_id,
                "birth_decade": birth_decade,
                "birth_region": birth_region,
                "lagna_rasi": lagna_rasi,
                "moon_rasi": moon_rasi,
                "moon_nakshatra": moon_nakshatra,
                "created_at": _now_iso(),
            },
            merge=True,
        )

    def record_claim_feedback(self, item: Dict[str, Any]) -> str:
        fid = str(uuid.uuid4())
        doc = dict(item)
        doc["id"] = fid
        doc["is_real_chart"] = 1 if item.get("is_real_chart", True) else 0
        doc["minute_sensitive"] = 1 if item.get("minute_sensitive", False) else 0
        doc["created_at"] = _now_iso()
        self.db.collection("claim_feedback").document(fid).set(doc)
        return fid

    def save_pending_blind_test(self, test_id: str, session_id: str, payload: Dict[str, Any]):
        self.db.collection("blind_test_pending").document(test_id).set(
            {
                "test_id": test_id,
                "session_id": session_id,
                "payload_json": json.dumps(payload),
                "created_at": _now_iso(),
            }
        )

    def pop_pending_blind_test(self, test_id: str) -> Optional[Dict[str, Any]]:
        ref = self.db.collection("blind_test_pending").document(test_id)
        snap = ref.get()
        if not snap.exists:
            return None
        data = snap.to_dict()
        ref.delete()
        return json.loads(data["payload_json"])

    def record_blind_test_run(self, run: Dict[str, Any]) -> str:
        rid = run["test_id"]
        doc = dict(run)
        doc["id"] = rid
        doc["created_at"] = _now_iso()
        self.db.collection("blind_test_runs").document(rid).set(doc)
        return rid

    def record_what_if_event(self, ev: Dict[str, Any]) -> str:
        eid = str(uuid.uuid4())
        doc = dict(ev)
        doc["id"] = eid
        doc["lagna_changed"] = 1 if ev.get("lagna_changed") else 0
        doc["created_at"] = _now_iso()
        self.db.collection("what_if_events").document(eid).set(doc)
        return eid

    def record_match_feedback(self, item: Dict[str, Any]) -> str:
        mid = str(uuid.uuid4())
        doc = dict(item)
        doc["id"] = mid
        doc["created_at"] = _now_iso()
        self.db.collection("match_feedback").document(mid).set(doc)
        return mid

    def ensure_session_code(
        self, session_id: str, display_handle: Optional[str] = None
    ) -> Dict[str, str]:
        ref = self.db.collection("session_links").document(session_id)
        snap = ref.get()
        if snap.exists:
            data = snap.to_dict()
            if display_handle is not None:
                handle = display_handle.strip()[:40]
                ref.set({"display_handle": handle, "updated_at": _now_iso()}, merge=True)
                data["display_handle"] = handle
            return {
                "session_id": session_id,
                "sync_code": data["sync_code"],
                "display_handle": data.get("display_handle", ""),
            }
        code = _generate_sync_code()
        handle = (display_handle or "").strip()[:40]
        ref.set({
            "session_id": session_id,
            "sync_code": code,
            "display_handle": handle,
            "updated_at": _now_iso(),
        })
        return {"session_id": session_id, "sync_code": code, "display_handle": handle}

    def resolve_sync_code(self, sync_code: str) -> Optional[Dict[str, str]]:
        norm = _normalize_sync_code(sync_code)
        snaps = list(
            self.db.collection("session_links").where("sync_code", "==", norm).limit(1).stream()
        )
        if not snaps:
            return None
        d = snaps[0].to_dict()
        return {
            "session_id": d["session_id"],
            "sync_code": d["sync_code"],
            "display_handle": d.get("display_handle", ""),
        }

    def get_session_history(self, session_id: str) -> Dict[str, Any]:
        meta = self.ensure_session_code(session_id)
        feedback_rows = [
            d.to_dict()
            for d in self.db.collection("claim_feedback").where("session_id", "==", session_id).stream()
        ]
        blind_rows = [
            d.to_dict()
            for d in self.db.collection("blind_test_runs").where("session_id", "==", session_id).stream()
        ]
        blind_rows.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        what_if_rows = list(
            self.db.collection("what_if_events").where("session_id", "==", session_id).stream()
        )
        return _format_session_history(meta, feedback_rows, blind_rows[:20], len(what_if_rows))

    def get_chat_quota(self, session_id: str, guest_limit: int = 3, auth_limit: int = 20) -> Dict[str, Any]:
        u_snap = self.db.collection("chat_usage").document(session_id).get()
        used = int(u_snap.to_dict().get("message_count", 0)) if u_snap.exists else 0
        accs = list(
            self.db.collection("user_accounts").where("session_id", "==", session_id).limit(1).stream()
        )
        user = None
        if accs:
            d = accs[0].to_dict()
            user = {
                "email": d["email"],
                "display_name": d.get("display_name", ""),
                "auth_provider": d.get("auth_provider", "email"),
            }
        is_auth = user is not None
        gate_on = os.environ.get("REQUIRE_CHAT_LOGIN", "false").lower() == "true"
        limit = auth_limit if (is_auth or not gate_on) else guest_limit
        return {
            "used": used,
            "limit": limit,
            "remaining": max(0, limit - used),
            "is_authenticated": is_auth,
            "login_gate_enabled": gate_on,
            "requires_login": gate_on and (not is_auth) and (used >= guest_limit),
            "user": user,
        }

    def increment_chat_usage(self, session_id: str) -> int:
        ref = self.db.collection("chat_usage").document(session_id)
        snap = ref.get()
        cur = int(snap.to_dict().get("message_count", 0)) if snap.exists else 0
        nxt = cur + 1
        ref.set({"session_id": session_id, "message_count": nxt, "updated_at": _now_iso()}, merge=True)
        return nxt

    def get_or_create_signing_secret(self) -> str:
        env_secret = os.environ.get("AUTH_SECRET", "").strip()
        if env_secret:
            return env_secret
        ref = self.db.collection("app_config").document("auth_signing_secret")
        snap = ref.get()
        if snap.exists:
            return snap.to_dict()["value"]
        val = secrets.token_urlsafe(32)
        ref.set({"value": val, "created_at": _now_iso()})
        return val

    def register_account(
        self, session_id: str, email: str, password_hash: str, display_name: str = ""
    ) -> Optional[Dict[str, Any]]:
        norm_email = email.strip().lower()
        clean_name = display_name.strip()[:40] or norm_email.split("@")[0]
        ref = self.db.collection("user_accounts").document(norm_email)
        snap = ref.get()
        if snap.exists:
            d = snap.to_dict()
            if d.get("password_hash"):
                return None
            target_sid = d["session_id"]
            ref.set({"password_hash": password_hash, "display_name": clean_name, "auth_provider": "password"}, merge=True)
        else:
            target_sid = session_id
            ref.set({
                "email": norm_email,
                "password_hash": password_hash,
                "display_name": clean_name,
                "session_id": target_sid,
                "auth_provider": "password",
                "created_at": _now_iso(),
            })
        meta = self.ensure_session_code(target_sid, display_handle=clean_name)
        quota = self.get_chat_quota(target_sid)
        return {
            "session_id": target_sid,
            "sync_code": meta["sync_code"],
            "user": {"email": norm_email, "display_name": clean_name, "auth_provider": "password"},
            "quota": quota,
        }

    def get_account_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        snap = self.db.collection("user_accounts").document(email.strip().lower()).get()
        return snap.to_dict() if snap.exists else None

    def login_or_register_account(
        self, session_id: str, email: str, display_name: str = "", auth_provider: str = "email"
    ) -> Dict[str, Any]:
        norm_email = email.strip().lower()
        clean_name = display_name.strip()[:40] or norm_email.split("@")[0]
        ref = self.db.collection("user_accounts").document(norm_email)
        snap = ref.get()
        if snap.exists:
            d = snap.to_dict()
            target_sid = d["session_id"]
            if display_name.strip():
                ref.set({"display_name": clean_name}, merge=True)
            else:
                clean_name = d.get("display_name") or clean_name
        else:
            target_sid = session_id
            ref.set({
                "email": norm_email,
                "display_name": clean_name,
                "session_id": target_sid,
                "auth_provider": auth_provider,
                "created_at": _now_iso(),
            })
        meta = self.ensure_session_code(target_sid, display_handle=clean_name)
        quota = self.get_chat_quota(target_sid)
        return {
            "session_id": target_sid,
            "sync_code": meta["sync_code"],
            "user": {"email": norm_email, "display_name": clean_name, "auth_provider": auth_provider},
            "quota": quota,
        }

    def get_evidence_summary(self) -> Dict[str, Any]:
        sessions = list(self.db.collection("analytics_sessions").stream())
        feedback_rows = [d.to_dict() for d in self.db.collection("claim_feedback").stream()]
        blind_rows = [d.to_dict() for d in self.db.collection("blind_test_runs").stream()]
        what_if_rows = [d.to_dict() for d in self.db.collection("what_if_events").stream()]
        match_rows = [d.to_dict() for d in self.db.collection("match_feedback").stream()]
        return _aggregate_evidence(
            total_sessions=len(sessions),
            feedback_rows=feedback_rows,
            blind_rows=blind_rows,
            what_if_rows=what_if_rows,
            match_rows=match_rows,
            backend="firestore",
        )


def _format_session_history(
    meta: Dict[str, str],
    feedback_rows: List[Dict[str, Any]],
    blind_rows: List[Dict[str, Any]],
    what_if_count: int,
) -> Dict[str, Any]:
    real_rows = [r for r in feedback_rows if int(r.get("is_real_chart", 1)) == 1]
    decoy_rows = [r for r in feedback_rows if int(r.get("is_real_chart", 1)) == 0]
    voted_claims: Dict[str, str] = {}
    for r in real_rows:
        if r.get("source_mode") == "my_chart":
            voted_claims[r["rule_id"]] = r["verdict"]
    return {
        "session_id": meta["session_id"],
        "sync_code": meta["sync_code"],
        "display_handle": meta.get("display_handle", ""),
        "voted_claims": voted_claims,
        "blind_tests": [
            {
                "test_id": b["test_id"],
                "real_score_pct": b["real_score_pct"],
                "decoy_score_pct": b["decoy_score_pct"],
                "lift_pct": b["lift_pct"],
                "decoy_shift_desc": b.get("decoy_shift_desc", ""),
                "created_at": b.get("created_at", ""),
            }
            for b in blind_rows
        ],
        "stats": {
            "total_votes": len(feedback_rows),
            "real_accuracy_pct": _score_rows(real_rows),
            "decoy_accuracy_pct": _score_rows(decoy_rows),
            "blind_tests_count": len(blind_rows),
            "what_if_count": what_if_count,
        },
    }


def _score_rows(rows: List[Dict[str, Any]]) -> Optional[float]:
    scored = [VERDICT_SCORES[r["verdict"]] for r in rows if r.get("verdict") in VERDICT_SCORES]
    if not scored:
        return None
    return round((sum(scored) / len(scored)) * 100.0, 1)


def _aggregate_evidence(
    total_sessions: int,
    feedback_rows: List[Dict[str, Any]],
    blind_rows: List[Dict[str, Any]],
    what_if_rows: List[Dict[str, Any]],
    match_rows: List[Dict[str, Any]],
    backend: str,
) -> Dict[str, Any]:
    real_votes = [r for r in feedback_rows if int(r.get("is_real_chart", 1)) == 1]
    decoy_votes = [r for r in feedback_rows if int(r.get("is_real_chart", 1)) == 0]

    # Overall claim accuracy
    real_acc = _score_rows(real_votes)
    decoy_acc = _score_rows(decoy_votes)

    # Blind test summary
    bt_count = len(blind_rows)
    if bt_count:
        bt_real = round(sum(float(r["real_score_pct"]) for r in blind_rows) / bt_count, 1)
        bt_decoy = round(sum(float(r["decoy_score_pct"]) for r in blind_rows) / bt_count, 1)
        bt_lift = round(sum(float(r["lift_pct"]) for r in blind_rows) / bt_count, 1)
        bt_beat = round(
            (sum(1 for r in blind_rows if float(r["real_score_pct"]) > float(r["decoy_score_pct"])) / bt_count) * 100.0,
            1,
        )
    else:
        bt_real = bt_decoy = bt_lift = bt_beat = None

    # Domain breakdown
    domains_map: Dict[str, Dict[str, List[Dict[str, Any]]]] = {}
    for r in feedback_rows:
        dom = r.get("domain", "general")
        bucket = domains_map.setdefault(dom, {"real": [], "decoy": []})
        if int(r.get("is_real_chart", 1)) == 1:
            bucket["real"].append(r)
        else:
            bucket["decoy"].append(r)

    by_domain = []
    for dom, b in sorted(domains_map.items()):
        r_acc = _score_rows(b["real"])
        d_acc = _score_rows(b["decoy"])
        by_domain.append(
            {
                "domain": dom,
                "real_accuracy_pct": r_acc,
                "decoy_accuracy_pct": d_acc,
                "lift_pct": round(r_acc - d_acc, 1) if (r_acc is not None and d_acc is not None) else None,
                "real_votes": len(b["real"]),
                "decoy_votes": len(b["decoy"]),
                "spot_on": sum(1 for x in b["real"] if x["verdict"] == "spot_on"),
                "partial": sum(1 for x in b["real"] if x["verdict"] == "partial"),
                "bullshit": sum(1 for x in b["real"] if x["verdict"] == "bullshit"),
            }
        )

    # Rule-level leaderboard
    rules_map: Dict[str, Dict[str, Any]] = {}
    for r in feedback_rows:
        rid = r["rule_id"]
        entry = rules_map.setdefault(
            rid,
            {
                "rule_id": rid,
                "rule_title": r.get("rule_title", rid),
                "rule_source": r.get("rule_source", "Classical Jyotish"),
                "domain": r.get("domain", "general"),
                "real": [],
                "decoy": [],
            },
        )
        if int(r.get("is_real_chart", 1)) == 1:
            entry["real"].append(r)
        else:
            entry["decoy"].append(r)

    rule_leaderboard = []
    for entry in rules_map.values():
        r_acc = _score_rows(entry["real"])
        d_acc = _score_rows(entry["decoy"])
        if len(entry["real"]) == 0 and len(entry["decoy"]) == 0:
            continue
        rule_leaderboard.append(
            {
                "rule_id": entry["rule_id"],
                "rule_title": entry["rule_title"],
                "rule_source": entry["rule_source"],
                "domain": entry["domain"],
                "real_accuracy_pct": r_acc,
                "decoy_accuracy_pct": d_acc,
                "real_votes": len(entry["real"]),
                "decoy_votes": len(entry["decoy"]),
                "spot_on": sum(1 for x in entry["real"] if x["verdict"] == "spot_on"),
                "bullshit": sum(1 for x in entry["real"] if x["verdict"] == "bullshit"),
            }
        )
    rule_leaderboard.sort(key=lambda x: (x["real_votes"], x["real_accuracy_pct"] or 0), reverse=True)

    # What-if stats
    wi_total = len(what_if_rows)
    wi_polls = [r for r in what_if_rows if r.get("preferred_alternate") in ("real", "alternate", "neither")]
    what_if_stats = {
        "total_explorations": wi_total,
        "lagna_flip_rate_pct": round(
            (sum(1 for r in what_if_rows if int(r.get("lagna_changed", 0)) == 1) / wi_total) * 100.0, 1
        )
        if wi_total
        else None,
        "poll_responses": len(wi_polls),
        "preferred_real_pct": round(
            (sum(1 for r in wi_polls if r["preferred_alternate"] == "real") / len(wi_polls)) * 100.0, 1
        )
        if wi_polls
        else None,
        "preferred_alternate_pct": round(
            (sum(1 for r in wi_polls if r["preferred_alternate"] == "alternate") / len(wi_polls)) * 100.0, 1
        )
        if wi_polls
        else None,
        "preferred_neither_pct": round(
            (sum(1 for r in wi_polls if r["preferred_alternate"] == "neither") / len(wi_polls)) * 100.0, 1
        )
        if wi_polls
        else None,
    }

    # Match feedback stats
    match_outcomes: Dict[str, Dict[str, int]] = {}
    for m in match_rows:
        vp = m.get("verdict_predicted", "Unknown")
        out = m.get("actual_outcome", "unknown")
        bucket = match_outcomes.setdefault(vp, {"thriving": 0, "mixed": 0, "strained": 0, "ended": 0, "total": 0})
        if out in bucket:
            bucket[out] += 1
        bucket["total"] += 1

    return {
        "storage_backend": backend,
        "privacy_notice": "No names, birth dates, birth times, or personal identifiers are stored in analytics.",
        "overview": {
            "total_sessions": total_sessions,
            "total_votes": len(feedback_rows),
            "real_chart_votes": len(real_votes),
            "decoy_chart_votes": len(decoy_votes),
            "overall_real_accuracy_pct": real_acc,
            "overall_decoy_accuracy_pct": decoy_acc,
            "overall_lift_pct": round(real_acc - decoy_acc, 1)
            if (real_acc is not None and decoy_acc is not None)
            else None,
            "blind_tests_completed": bt_count,
            "what_if_explorations": wi_total,
            "match_ratings": len(match_rows),
        },
        "blind_test": {
            "completed": bt_count,
            "avg_real_accuracy_pct": bt_real,
            "avg_decoy_accuracy_pct": bt_decoy,
            "net_lift_pct": bt_lift,
            "real_beat_decoy_pct": bt_beat,
        },
        "by_domain": by_domain,
        "rule_leaderboard": rule_leaderboard[:25],
        "what_if": what_if_stats,
        "matchmaking": {
            "total_ratings": len(match_rows),
            "by_predicted_verdict": match_outcomes,
        },
    }


_store_instance = None


def get_store():
    global _store_instance
    if _store_instance is None:
        if STORAGE_BACKEND == "firestore":
            _store_instance = FirestoreStore()
        else:
            _store_instance = SQLiteStore()
    return _store_instance
