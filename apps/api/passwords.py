import hashlib
import hmac
import secrets

_N, _R, _P = 2**14, 8, 1
_DUMMY = "0" * 32 + "$" + "0" * 128


def _derive(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=64)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}${_derive(password, salt).hex()}"


def verify_password(password: str, stored: str | None) -> bool:
    """Runs the full hash even when no account exists, so timing does not reveal accounts."""
    salt_hex, _, digest_hex = (stored or _DUMMY).partition("$")
    try:
        expected = bytes.fromhex(digest_hex)
        actual = _derive(password, bytes.fromhex(salt_hex))
    except ValueError:
        return False
    return hmac.compare_digest(actual, expected) and stored is not None
