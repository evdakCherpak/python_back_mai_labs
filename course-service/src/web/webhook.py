import hashlib
import hmac
import time
from typing import Annotated

from fastapi import APIRouter, Header, Request, Response

from src.application.checks import accept_result
from src.domain.policies import require
from src.web.schemas import CheckEvent

router = APIRouter(prefix="/api/v1/webhooks", tags=["Checks"])


@router.post("/checks", status_code=204)
async def checks(
    request: Request,
    body: CheckEvent,
    x_signature: Annotated[str, Header()],
    x_timestamp: Annotated[int, Header()],
):
    state = request.app.state
    key = state.config.webhook_key.get_secret_value()
    payload = str(x_timestamp).encode() + b"." + await request.body()
    expected = hmac.new(key.encode(), payload, hashlib.sha256).hexdigest()
    require(
        bool(key)
        and abs(time.time() - x_timestamp) <= state.config.webhook_skew
        and hmac.compare_digest(expected.encode(), x_signature.encode()),
        401,
        "INVALID_SIGNATURE",
        "Invalid event signature",
    )
    async with state.database.transaction() as repo:
        await accept_result(
            repo, body.model_dump(mode="json"), state.clock(), state.config.max_check_runs
        )
    return Response(status_code=204)
