from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.domain.policies import Actor, ServiceError

bearer = HTTPBearer(auto_error=False)


def actor(
    request: Request, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> Actor:
    config = request.app.state.config
    key = config.jwt_key.get_secret_value()
    if credentials and key:
        try:
            claims = jwt.decode(
                credentials.credentials,
                key,
                algorithms=[config.jwt_algorithm],
                audience=config.jwt_audience,
                issuer=config.jwt_issuer,
                options={"require": ["sub", "exp", "iss", "aud"]},
            )
            roles = claims.get("realm_access", {}).get("roles", [])
            if not isinstance(roles, list):
                roles = []
            role = next(
                (
                    role
                    for role in ("admin", "professor", "student")
                    if role == claims.get("role") or role in roles
                ),
                None,
            )
            if role:
                return Actor(str(UUID(claims["sub"])), role)
        except (jwt.PyJWTError, ValueError, TypeError, AttributeError):
            pass
    raise ServiceError(401, "TOKEN_INVALID", "Valid bearer token required")


Principal = Annotated[Actor, Depends(actor)]
