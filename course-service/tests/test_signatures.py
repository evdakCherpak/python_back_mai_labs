import hashlib
import hmac

import pytest

from src.domain.policies import ServiceError
from src.infrastructure.signatures import HmacVerifier


def test_signature_uses_exact_bytes_and_expires():
    body = b'{"value": 1}'
    signature = hmac.new(b"private", b"100." + body, hashlib.sha256).hexdigest()
    verify = HmacVerifier("private", 30, lambda: 129)
    verify.check(body, 100, signature)
    with pytest.raises(ServiceError):
        verify.check(b'{"value":1}', 100, signature)
    with pytest.raises(ServiceError):
        HmacVerifier("private", 30, lambda: 131).check(body, 100, signature)
