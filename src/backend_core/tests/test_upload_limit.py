"""Exercise the actual receive gate, independently of multipart validation."""

import pytest

from app.upload_limit import GenerationBodyLimit


@pytest.mark.asyncio
@pytest.mark.parametrize("size,status", [(15, 200), (16, 200), (17, 413)])
async def test_actual_body_boundary(size, status):
    sent, delivered = [], []

    async def downstream(scope, receive, send):
        delivered.append((await receive())["body"])
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    messages = iter([
        {"type": "http.request", "body": b"x" * 8, "more_body": True},
        {"type": "http.request", "body": b"x" * (size - 8), "more_body": False},
    ])

    async def receive():
        return next(messages)

    async def send(message):
        sent.append(message)

    await GenerationBodyLimit(downstream, 16)(
        {"type": "http", "method": "POST", "path": "/api/v1/generations", "headers": []},
        receive, send,
    )
    assert sent[0]["status"] == status
    assert delivered == ([b"x" * size] if status == 200 else [])
    assert dict(sent[0]["headers"])[b"x-request-id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("length,status", [(b"17", 413), (b"-1", 400), (b"9" * 5000, 413)])
async def test_advertised_excess_never_reads_or_calls_parser(length, status):
    async def forbidden(*args):
        raise AssertionError("Body and parser must not be accessed")

    sent = []

    async def send(message):
        sent.append(message)

    await GenerationBodyLimit(forbidden, 16)(
        {"type": "http", "method": "POST", "path": "/api/v1/generations/",
         "headers": [(b"content-length", length)]}, forbidden, send,
    )
    assert sent[0]["status"] == status


@pytest.mark.asyncio
async def test_cors_remains_on_rejection():
    from starlette.middleware.cors import CORSMiddleware

    async def forbidden(*args):
        raise AssertionError("Parser must not run")

    sent = []

    async def send(message):
        sent.append(message)

    app = CORSMiddleware(GenerationBodyLimit(forbidden, 16), allow_origins=["http://frontend"])
    await app({"type": "http", "method": "POST", "path": "/api/v1/generations",
               "headers": [(b"content-length", b"17"), (b"origin", b"http://frontend")]}, forbidden, send)
    assert dict(sent[0]["headers"])[b"access-control-allow-origin"] == b"http://frontend"


@pytest.mark.asyncio
async def test_false_small_length_still_checks_actual_body():
    async def forbidden(*args):
        raise AssertionError("Parser must not run")

    async def receive():
        return {"type": "http.request", "body": b"x" * 17, "more_body": False}

    sent = []

    async def send(message):
        sent.append(message)

    await GenerationBodyLimit(forbidden, 16)(
        {"type": "http", "method": "POST", "path": "/api/v1/generations",
         "headers": [(b"content-length", b"1")]}, receive, send,
    )
    assert sent[0]["status"] == 413


@pytest.mark.asyncio
async def test_file_closed_on_downstream_failure(monkeypatch):
    from tempfile import SpooledTemporaryFile
    import app.upload_limit as module

    opened = []

    def tracked_file(**kwargs):
        handle = SpooledTemporaryFile(**kwargs)
        opened.append(handle)
        return handle

    monkeypatch.setattr(module, "SpooledTemporaryFile", tracked_file)

    async def fail(*args):
        raise RuntimeError("Parser failure")

    async def receive():
        return {"type": "http.request", "body": b"x", "more_body": False}

    with pytest.raises(RuntimeError, match="Parser failure"):
        await GenerationBodyLimit(fail, 16)(
            {"type": "http", "method": "POST", "path": "/api/v1/generations", "headers": []},
            receive, fail,
        )
    assert opened and opened[0].closed
