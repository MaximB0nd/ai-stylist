"""Safe validation responses and correlated feedback request diagnostics."""

import logging
import math
from uuid import uuid4

from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger(__name__)
FEEDBACK_FIELDS = frozenset({"name", "email", "comment"})


def validation_details(errors: list[dict]) -> list[dict]:
    """Keep contract metadata, excluding raw input and arbitrary context objects."""
    return [{"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
            for error in errors]


def log_validation(scope: Scope, errors: list[dict]) -> None:
    state = scope.get("state", {})
    request_id = state.get("feedback_request_id")
    if request_id is None:
        return
    state["validation_error_count"] = len(errors)
    fields = sorted({str(part) for error in errors for part in error.get("loc", ())
                     if part in FEEDBACK_FIELDS})
    nonfinite = sum(isinstance(error.get("input"), float)
                    and not math.isfinite(error["input"]) for error in errors)
    logger.warning("request_id=%s stage=validation fields=%s errors=%d nonfinite=%d "
                   "expected_status=422", request_id, ",".join(fields) or "other",
                   len(errors), nonfinite)


class FeedbackDiagnosticsMiddleware:
    """Observe status without reading the body or exposing user-controlled IDs."""

    def __init__(self, app: ASGIApp, path: str) -> None:
        self.app = app
        self.path = path

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (scope["type"] != "http" or scope["path"] != self.path
                or scope["method"] != "POST"):
            await self.app(scope, receive, send)
            return
        request_id = uuid4().hex
        state = scope.setdefault("state", {})
        state["feedback_request_id"] = request_id
        logger.info("request_id=%s stage=received operation=create_feedback", request_id)

        async def observed_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                message = {**message, "headers": [
                    *message.get("headers", []), (b"x-request-id", request_id.encode("ascii"))]}
                logger.info("request_id=%s stage=response status=%d validation_errors=%d",
                            request_id, message["status"], state.get("validation_error_count", 0))
            await send(message)

        try:
            await self.app(scope, receive, observed_send)
        except Exception as error:
            logger.error("request_id=%s stage=exception exception_type=%s",
                         request_id, type(error).__name__)
            raise
