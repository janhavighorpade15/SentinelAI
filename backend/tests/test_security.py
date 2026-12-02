from datetime import timedelta

from app.core.security import create_access_token, decode_token, get_password_hash, verify_password


def test_password_hash_round_trip() -> None:
    password = "StrongPass123!"
    hashed = get_password_hash(password)
    assert verify_password(password, hashed) is True


def test_token_round_trip() -> None:
    token = create_access_token("user-id", {"role": "admin"})
    payload = decode_token(token)
    assert payload["sub"] == "user-id"
    assert payload["role"] == "admin"