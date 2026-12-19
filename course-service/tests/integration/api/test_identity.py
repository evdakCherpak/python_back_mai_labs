import time
from uuid import uuid4

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from src.bootstrap import create_app
from src.config import Settings


def test_keycloak_realm_roles_use_the_configured_public_key():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    config = Settings(
        _env_file=None, database_url="memory", jwt_algorithm="RS256", jwt_key=public.decode()
    )
    claims = {
        "sub": str(uuid4()),
        "realm_access": {"roles": ["student"]},
        "iss": config.jwt_issuer,
        "aud": config.jwt_audience,
        "exp": int(time.time()) + 600,
    }
    with TestClient(create_app(config)) as client:
        for overrides, expected in [
            ({}, 200),
            ({"exp": 1}, 401),
            ({"aud": "another-service"}, 401),
            ({"realm_access": {"roles": "student"}}, 401),
        ]:
            token = jwt.encode({**claims, **overrides}, private, algorithm="RS256")
            response = client.get("/api/v1/courses", headers={"Authorization": f"Bearer {token}"})
            assert response.status_code == expected
