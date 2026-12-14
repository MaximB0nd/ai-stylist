"""Bound generation bodies before the framework creates multipart uploads."""

import asyncio
import logging
from tempfile import SpooledTemporaryFile
from uuid import uuid4

from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)
MEMORY_BYTES = 1024 * 1024
REPLAY_BYTES = 64 * 1024


async def _file_call(function, *args):
    """Finish file I/O before cancellation can close its underlying resource."""
    pending = asyncio.create_task(run_in_threadpool(function, *args))
    try:
        return await asyncio.shield(pending)
    except asyncio.CancelledError:
        while not pending.done():
            try:
                await asyncio.shield(pending)
            except asyncio.CancelledError:
                continue
            except Exception:
                break
        if pending.done() and not pending.cancelled():
            pending.exception()
        raise


class GenerationBodyLimit:
    """Stage one bounded body, then replay it to the multipart parser."""

    def __init__(self, app, limit_bytes: int, path: str = "/api/v1/generations"):
        self.app = app
        self.limit_bytes = limit_bytes
        self.path = path

    async def __call__(self, scope, receive, send):
        if (scope["type"] != "http" or scope["method"] != "POST"
                or scope["path"].rstrip("/") != self.path):
            return await self.app(scope, receive, send)

        request_id = uuid4().hex
        headers = [(key.lower(), value) for key, value in scope["headers"]]
        lengths = [value for key, value in headers if key == b"content-length"]

        async def reject(code, status, accepted=0, received=0):
            logger.warning(
                "request_id=%s code=%s limit_bytes=%d accepted_bytes=%d received_bytes=%d",
                request_id, code, self.limit_bytes, accepted, received,
            )
            response = JSONResponse(
                {"detail": "Request body rejected", "code": code, "request_id": request_id},
                status_code=status, headers={"X-Request-ID": request_id},
            )
            await response(scope, receive, send)

        if lengths:
            if len(lengths) != 1 or not lengths[0].isdigit():
                return await reject("UPLOAD_LENGTH_INVALID", 400)
            # Compare decimal strings before int conversion to avoid huge integer input.
            value = lengths[0].lstrip(b"0") or b"0"
            maximum = str(self.limit_bytes).encode("ascii")
            if len(value) > len(maximum) or (len(value) == len(maximum) and value > maximum):
                return await reject("UPLOAD_BODY_LIMIT", 413)

        accepted = 0
        # A context manager also closes the file on cancellation or parser errors.
        with SpooledTemporaryFile(max_size=MEMORY_BYTES, mode="w+b") as staged:
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    logger.info("request_id=%s code=UPLOAD_DISCONNECTED accepted_bytes=%d", request_id, accepted)
                    return
                chunk = message.get("body", b"")
                if len(chunk) > self.limit_bytes - accepted:
                    return await reject("UPLOAD_BODY_LIMIT", 413, accepted, accepted + len(chunk))
                if accepted <= MEMORY_BYTES < accepted + len(chunk):
                    await _file_call(staged.rollover)
                await _file_call(staged.write, chunk)
                accepted += len(chunk)
                if not message.get("more_body", False):
                    break

            staged.seek(0)
            remaining = accepted
            finished = False

            async def replay():
                nonlocal remaining, finished
                if finished:
                    return await receive()
                chunk = await _file_call(staged.read, REPLAY_BYTES)
                remaining -= len(chunk)
                finished = remaining == 0
                return {"type": "http.request", "body": chunk, "more_body": not finished}

            async def correlated_send(message):
                if message["type"] == "http.response.start":
                    message = dict(message)
                    message["headers"] = list(message.get("headers", [])) + [
                        (b"x-request-id", request_id.encode("ascii")),
                    ]
                await send(message)

            await self.app(scope, replay, correlated_send)
