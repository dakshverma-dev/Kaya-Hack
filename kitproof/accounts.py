"""Accounts, signed sessions and durable per-account workspaces for the hosted app.

Passwords are hashed with scrypt. A session is a signed, expiring token that names
the account and its session version, so "sign out everywhere" and a password
change revoke every older session. Account records and workspace databases live
in a small key-value storage: Vercel Blob when BLOB_READ_WRITE_TOKEN is set,
otherwise a local folder. Only the hosted (public) mode uses this module.
"""
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import threading
import time

PASSWORD_MIN, PASSWORD_MAX = 10, 200
SESSION_TTL = 14 * 24 * 3600
LOCK_AFTER, LOCK_SECONDS = 5, 15 * 60
SCRYPT = {"n": 2 ** 14, "r": 8, "p": 1, "dklen": 32}
EMAIL = re.compile(r"[^@\s<>\"']{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,63}\Z")


class AccountError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


# --- Storage ---------------------------------------------------------------------------------

class LocalStorage:
    """Files under one folder; keys are slash-separated names without dots-only parts."""

    def __init__(self, root):
        self.root = Path(root)
        self.kind = "local"

    def _path(self, key):
        if not re.fullmatch(r"[A-Za-z0-9_-]+(/[A-Za-z0-9_.-]+)*", key) or ".." in key:
            raise AccountError("invalid_key", "Invalid storage key")
        return self.root / key

    def load(self, key):
        path = self._path(key)
        if not path.is_file():
            return None
        data = path.read_bytes()
        return data, hashlib.sha256(data).hexdigest()

    def version(self, key):
        found = self.load(key)
        return found[1] if found else None

    def save(self, key, data):
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(path.name + f".{secrets.token_hex(4)}.tmp")
        partial.write_bytes(data)
        os.replace(partial, path)
        return hashlib.sha256(data).hexdigest()

    def delete(self, key):
        self._path(key).unlink(missing_ok=True)


class BlobStorage:
    """Private Vercel Blob objects under one prefix (needs BLOB_READ_WRITE_TOKEN)."""

    def __init__(self, prefix="kitproof"):
        from vercel.blob import sync as blob  # optional dependency for hosting
        self.blob = blob
        self.prefix = prefix.strip("/")
        self.kind = "vercel_blob"

    def _path(self, key):
        return f"{self.prefix}/{key}"

    def load(self, key):
        try:
            result = self.blob.get_blob(self._path(key), access="private")
        except self.blob.BlobNotFoundError:
            return None
        etag = getattr(result.metadata, "etag", None) or hashlib.sha256(result.body).hexdigest()
        return bytes(result.body), etag

    def version(self, key):
        try:
            return self.blob.head_blob(self._path(key)).etag
        except self.blob.BlobNotFoundError:
            return None

    def save(self, key, data):
        result = self.blob.put_blob(self._path(key), bytes(data), access="private", allow_overwrite=True,
                                    content_type="application/octet-stream", cache_control_max_age=60)
        return result.etag

    def delete(self, key):
        try:
            self.blob.delete_blob(self._path(key))
        except self.blob.BlobNotFoundError:
            pass


def storage_from_env(root):
    if os.environ.get("BLOB_READ_WRITE_TOKEN"):
        return BlobStorage(os.environ.get("KITPROOF_BLOB_PREFIX", "kitproof"))
    return LocalStorage(root)


def secret_from_env(root):
    """Signing key: KITPROOF_SECRET_KEY, else derived from the Blob token, else a local key file."""
    configured = os.environ.get("KITPROOF_SECRET_KEY")
    if configured:
        if len(configured) < 32:
            raise AccountError("weak_secret", "KITPROOF_SECRET_KEY must be at least 32 characters")
        return configured.encode()
    blob_token = os.environ.get("BLOB_READ_WRITE_TOKEN")
    if blob_token:
        # Every instance can derive the same signing key without a second secret to manage.
        return hmac.new(blob_token.encode(), b"kitproof-session-signing-v1", hashlib.sha256).hexdigest().encode()
    path = Path(root) / "session-secret.key"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(secrets.token_urlsafe(48))
        try:
            path.chmod(0o600)
        except OSError:
            pass
    return path.read_text().strip().encode()


# --- Accounts --------------------------------------------------------------------------------

def normalise_email(email):
    if not isinstance(email, str):
        raise AccountError("invalid_email", "Enter a valid email address")
    email = email.strip().lower()
    if len(email) > 254 or not EMAIL.fullmatch(email):
        raise AccountError("invalid_email", "Enter a valid email address")
    return email


def check_password(password, email=""):
    if not isinstance(password, str) or not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
        raise AccountError("weak_password", f"Use a password of {PASSWORD_MIN} to {PASSWORD_MAX} characters")
    if len(set(password)) < 4:
        raise AccountError("weak_password", "Use a less repetitive password")
    if email and password.lower() in {email, email.split("@")[0]}:
        raise AccountError("weak_password", "Your password cannot be your email address")
    return password


def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, maxmem=64 * 1024 * 1024, **SCRYPT)
    return f"scrypt${SCRYPT['n']}${SCRYPT['r']}${SCRYPT['p']}${_b64(salt)}${_b64(digest)}"


def verify_password(password, stored):
    try:
        scheme, n, r, p, salt, digest = stored.split("$")
        if scheme != "scrypt":
            return False
        actual = hashlib.scrypt(password.encode(), salt=_unb64(salt), n=int(n), r=int(r), p=int(p),
                                dklen=len(_unb64(digest)), maxmem=64 * 1024 * 1024)
        return hmac.compare_digest(actual, _unb64(digest))
    except (ValueError, TypeError):
        return False


_DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


class Accounts:
    def __init__(self, storage, secret, *, clock=time.time):
        self.storage = storage
        self.secret = secret
        self.clock = clock
        self._cache = {}
        self._lock = threading.Lock()

    @staticmethod
    def key_for(email):
        return hashlib.sha256(normalise_email(email).encode()).hexdigest()

    def _record_key(self, key):
        return f"accounts/{key}.json"

    def _load(self, key, *, fresh=False):
        now = self.clock()
        cached = self._cache.get(key)
        if cached and not fresh and now - cached[0] < 10:
            return dict(cached[1])
        found = self.storage.load(self._record_key(key))
        record = json.loads(found[0]) if found else None
        if record:
            self._cache[key] = (now, record)
        return dict(record) if record else None

    def _store(self, key, record):
        self.storage.save(self._record_key(key), json.dumps(record, sort_keys=True).encode())
        self._cache[key] = (self.clock(), record)

    @staticmethod
    def public(record):
        return {"email": record["email"], "name": record["name"], "created_at": record["created_at"],
                "workspace": record["workspace"]}

    def create(self, email, password, name=""):
        email = normalise_email(email)
        check_password(password, email)
        name = (name or "").strip()[:60] or email.split("@")[0]
        if any(ch in name for ch in "<>\"'`"):
            raise AccountError("invalid_name", "Use a name without angle brackets or quotes")
        key = self.key_for(email)
        with self._lock:
            if self._load(key, fresh=True):
                raise AccountError("account_exists", "An account with this email already exists. Sign in instead.")
            record = {"email": email, "name": name, "password": hash_password(password),
                      "created_at": int(self.clock()), "workspace": "u-" + secrets.token_urlsafe(18),
                      "session_version": 1, "failed": 0, "locked_until": 0}
            self._store(key, record)
        return key, record

    def authenticate(self, email, password):
        generic = AccountError("bad_credentials", "Email or password is incorrect")
        try:
            key = self.key_for(email)
        except AccountError:
            verify_password(str(password), _DUMMY_HASH)
            raise generic from None
        record = self._load(key, fresh=True)
        if not record:
            verify_password(str(password), _DUMMY_HASH)  # same cost whether or not the account exists
            raise generic
        now = self.clock()
        if record.get("locked_until", 0) > now:
            minutes = max(1, int((record["locked_until"] - now + 59) // 60))
            raise AccountError("locked", f"Too many attempts. Try again in {minutes} minute(s).")
        if not isinstance(password, str) or not verify_password(password, record["password"]):
            record["failed"] = record.get("failed", 0) + 1
            if record["failed"] >= LOCK_AFTER:
                record["failed"], record["locked_until"] = 0, int(now + LOCK_SECONDS)
            self._store(key, record)
            raise generic
        if record.get("failed") or record.get("locked_until"):
            record["failed"], record["locked_until"] = 0, 0
            self._store(key, record)
        return key, record

    # Sessions
    def issue(self, key, record):
        payload = {"k": key, "v": record["session_version"], "exp": int(self.clock() + SESSION_TTL),
                   "n": secrets.token_urlsafe(6)}
        body = _b64(json.dumps(payload, separators=(",", ":")).encode())
        signature = _b64(hmac.new(self.secret, body.encode(), hashlib.sha256).digest())
        return f"{body}.{signature}"

    def read(self, token):
        """Return (key, record) for a valid session token, else None."""
        if not isinstance(token, str) or token.count(".") != 1 or len(token) > 600:
            return None
        body, signature = token.split(".")
        expected = _b64(hmac.new(self.secret, body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            return None
        try:
            payload = json.loads(_unb64(body))
        except ValueError:
            return None
        if not isinstance(payload, dict) or payload.get("exp", 0) < self.clock():
            return None
        key = payload.get("k")
        if not isinstance(key, str) or not re.fullmatch(r"[0-9a-f]{64}", key):
            return None
        record = self._load(key)
        if not record or record.get("session_version") != payload.get("v"):
            return None
        return key, record

    def revoke_sessions(self, key):
        record = self._load(key, fresh=True)
        record["session_version"] += 1
        self._store(key, record)
        return record

    def change_password(self, key, current, new):
        record = self._load(key, fresh=True)
        if not verify_password(str(current), record["password"]):
            raise AccountError("bad_credentials", "Your current password is incorrect")
        check_password(new, record["email"])
        record["password"] = hash_password(new)
        record["session_version"] += 1
        self._store(key, record)
        return record

    def delete(self, key, password):
        record = self._load(key, fresh=True)
        if not record or not verify_password(str(password), record["password"]):
            raise AccountError("bad_credentials", "Your password is incorrect")
        self.storage.delete(f"workspaces/{record['workspace']}.sqlite3")
        self.storage.delete(self._record_key(key))
        self._cache.pop(key, None)
        return record
