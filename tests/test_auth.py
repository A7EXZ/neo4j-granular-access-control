import pytest
from fastapi import HTTPException

from app.core.auth import create_jwt, resolve_user_id, verify_jwt


def test_hs256_jwt_roundtrip_resolves_subject():
    token = create_jwt("alice_it")

    claims = verify_jwt(token)

    assert claims["sub"] == "alice_it"


def test_authorization_header_takes_precedence_over_debug_user_id():
    token = create_jwt("boss_ceo")

    user_id = resolve_user_id(f"Bearer {token}", "alice_it")

    assert user_id == "boss_ceo"


def test_invalid_jwt_signature_is_rejected():
    token = create_jwt("alice_it")
    header, payload, signature = token.split(".")
    tampered_signature = ("a" if signature[0] != "a" else "b") + signature[1:]
    tampered_token = f"{header}.{payload}.{tampered_signature}"

    with pytest.raises(HTTPException):
        verify_jwt(tampered_token)
