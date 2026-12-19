from typing import Annotated

from fastapi import APIRouter, Header, Request, Response

from src.application.checks import accept_result
from src.application.ports import SignatureVerifier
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
    verifier: SignatureVerifier = state.verifier
    verifier.check(await request.body(), x_timestamp, x_signature)
    async with state.database.transaction() as repo:
        applied = await accept_result(
            repo, body.model_dump(mode="json"), state.clock(), state.config.max_check_runs
        )
    if applied and state.cache is not None:
        await state.cache.invalidate(str(body.submission_id), str(body.run_id))
    return Response(status_code=204)
