"""
Field-level encryption for sensitive data (tokens, credentials).
Uses Fernet symmetric encryption (AES-128-CBC with HMAC).

Every token stored in the DB goes through encrypt() before writing
and decrypt() after reading. If the encryption key is lost, all
stored tokens become unrecoverable — this is by design.
"""

import base64
import hashlib
import logging

from cryptography.fernet import Fernet, InvalidToken
from service.config import get_settings

logger = logging.getLogger("strobee.crypto")

_fernet: Fernet | None = None


def _get_fernet() -> Fernet:
    """Lazy-init Fernet cipher from ENCRYPTION_KEY env var."""
    global _fernet
    if _fernet is None:
        settings = get_settings()
        key = settings.encryption_key
        if not key:
            raise RuntimeError(
                "ENCRYPTION_KEY not set. Generate one with: "
                "python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
            )
        # If the key isn't valid base64 Fernet key, derive one from it
        try:
            _fernet = Fernet(key.encode())
        except Exception:
            # Derive a valid Fernet key from arbitrary string
            derived = base64.urlsafe_b64encode(
                hashlib.sha256(key.encode()).digest()
            )
            _fernet = Fernet(derived)
    return _fernet


def encrypt(plaintext: str) -> str:
    """Encrypt a string. Returns base64-encoded ciphertext."""
    if not plaintext:
        return plaintext
    f = _get_fernet()
    return f.encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt(ciphertext: str) -> str:
    """Decrypt a string. Returns plaintext."""
    if not ciphertext:
        return ciphertext
    f = _get_fernet()
    try:
        return f.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        # If decryption fails, the value might be stored in plaintext (pre-migration)
        logger.warning("Decryption failed — value may be plaintext (pre-migration)")
        return ciphertext


def encrypt_dict(data: dict) -> dict:
    """Encrypt sensitive fields in a dict (for meta_data JSONB)."""
    if not data:
        return data
    sensitive_keys = {"password", "secret", "token", "api_key"}
    result = dict(data)
    for key, value in result.items():
        if isinstance(value, str) and any(s in key.lower() for s in sensitive_keys):
            result[key] = encrypt(value)
    return result


def decrypt_dict(data: dict) -> dict:
    """Decrypt sensitive fields in a dict."""
    if not data:
        return data
    sensitive_keys = {"password", "secret", "token", "api_key"}
    result = dict(data)
    for key, value in result.items():
        if isinstance(value, str) and any(s in key.lower() for s in sensitive_keys):
            result[key] = decrypt(value)
    return result
