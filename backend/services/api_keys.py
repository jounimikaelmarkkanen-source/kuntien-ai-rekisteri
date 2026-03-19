from __future__ import annotations

"""API-avainten generointi ja validointi."""

import hashlib
import secrets


def generate_api_key() -> tuple[str, str, str]:
    """Generoi uusi API-avain.

    Returns:
        Tuple (full_key, prefix, key_hash) — tallenna vain hash kantaan.
        Etuliite on muotoa "air_<12 merkkiä>".
        Koko avain on muotoa "air_<48 hex-merkkiä>".
    """
    key = f"air_{secrets.token_hex(24)}"
    prefix = key[:12]
    key_hash = hashlib.sha256(key.encode()).hexdigest()
    return key, prefix, key_hash


def verify_api_key(key: str, key_hash: str) -> bool:
    """Tarkista API-avain hajautusarvoa vasten."""
    return hashlib.sha256(key.encode()).hexdigest() == key_hash


# Sallitut scopet — tarkistus endpointissa
VALID_SCOPES = {
    "read:systems",
    "write:systems",
    "read:fria",
    "write:fria",
    "read:export",
    "read:reports",
}
