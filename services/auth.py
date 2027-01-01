"""Production email/password hashing (PBKDF2-HMAC-SHA256) and HMAC-SHA256 session tokens.

Uses Python standard library only (portable across macOS LibreSSL & Linux OpenSSL):
  - Passwords hashed with OWASP-standard PBKDF2-HMAC-SHA256 (310,000 iterations) + 16-byte random salt.
  - Stateless signed Bearer tokens (30-day expiry) verified via constant-time HMAC.
"""
import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any, Dict, Optional

TOKEN_TTL_SECONDS = 30 * 24 * 3600  # 30 days
PBKDF2_ITERATIONS = 310_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS, dklen=32)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${base64.urlsafe_b64encode(salt).decode()}${base64.urlsafe_b64encode(dk).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        parts = stored_hash.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
            return False
        iters = int(parts[1])
        salt = base64.urlsafe_b64decode(parts[2].encode())
        expected = base64.urlsafe_b64decode(parts[3].encode())
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters, dklen=32)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def _b64u_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _b64u_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + pad).encode())


def create_token(email: str, session_id: str, display_name: str, secret: str) -> str:
    payload = {
        "sub": email.lower(),
        "sid": session_id,
        "name": display_name,
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    body = _b64u_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = _b64u_encode(hmac.new(secret.encode("utf-8"), body.encode("utf-8"), hashlib.sha256).digest())
    return f"{body}.{sig}"


def verify_token(token: str, secret: str) -> Optional[Dict[str, Any]]:
    try:
        body, sig = token.strip().split(".", 1)
        expected_sig = _b64u_encode(
            hmac.new(secret.encode("utf-8"), body.encode("utf-8"), hashlib.sha256).digest()
        )
        if not hmac.compare_digest(sig, expected_sig):
            return None
        payload = json.loads(_b64u_decode(body).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None
