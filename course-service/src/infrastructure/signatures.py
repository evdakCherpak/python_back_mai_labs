import hashlib
import hmac
from collections.abc import Callable
from time import time

from src.domain.policies import require


class HmacVerifier:
    def __init__(self, secret: str, skew: int, clock: Callable[[], float] = time):
        self.key = secret.encode()
        self.skew = skew
        self.clock = clock

    def check(self, body: bytes, timestamp: int, signature: str) -> None:
        payload = str(timestamp).encode() + b"." + body
        expected = hmac.new(self.key, payload, hashlib.sha256).hexdigest()
        require(
            bool(self.key)
            and abs(self.clock() - timestamp) <= self.skew
            and hmac.compare_digest(expected.encode(), signature.encode()),
            401,
            "INVALID_SIGNATURE",
            "Invalid event signature",
        )
