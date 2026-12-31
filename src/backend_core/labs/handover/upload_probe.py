"""Send real HTTP uploads and inspect real PostgreSQL, MinIO and server FDs."""

import argparse
import asyncio
import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import time

import httpx
from PIL import Image
from sqlalchemy import select

from app.db.session import AsyncSessionLocal, engine
from app.models.album import Album
from app.services.storage_service import StorageService

RESULTS = Path("/results")
MARKER = b"PZ07_PRIVATE_PAYLOAD_MARKER"
BOUNDARY = "PZ07BOUNDARY2026"


def body_of_size(size):
    image = io.BytesIO()
    Image.new("RGB", (32, 32), (14, 27, 38)).save(image, format="PNG")
    png = image.getvalue()
    parts = []
    for name, value in dict(
        age="25",
        height="175",
        gender="m",
        situation="street",
        styles="casual",
        shoes="sneakers",
        impressions="confident",
    ).items():
        parts.append(
            f'--{BOUNDARY}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        )
    for name in ("face_photo", "body_photo"):
        parts.append(
            f'--{BOUNDARY}\r\nContent-Disposition: form-data; name="{name}"; filename="photo.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
            + png
            + b"\r\n"
        )
    # An additional ignored file keeps the request syntactically valid at any
    # whole-body boundary, without violating the 10 MiB source-photo contract.
    parts.append(
        f'--{BOUNDARY}\r\nContent-Disposition: form-data; name="padding"; filename="padding.bin"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()
    )
    prefix = b"".join(parts)
    suffix = f"\r\n--{BOUNDARY}--\r\n".encode()
    padding = size - len(prefix) - len(suffix)
    assert padding >= len(MARKER)
    return prefix + MARKER + b"x" * (padding - len(MARKER)) + suffix


def temporary_files():
    result = []
    for fd in Path("/proc/1/fd").iterdir():
        try:
            target = os.readlink(fd)
            if "/tmp/uploads/" in target:
                result.append({"fd": fd.name, "bytes": fd.stat().st_size})
        except (FileNotFoundError, PermissionError):
            continue
    return result


async def snapshot(storage):
    async with AsyncSessionLocal() as session:
        rows = (
            await session.execute(
                select(Album.id, Album.source_face_key, Album.source_body_key)
            )
        ).all()
    objects = await asyncio.to_thread(
        lambda: sorted(
            (obj.object_name, obj.size, obj.etag)
            for obj in storage.client.list_objects(storage.bucket, recursive=True)
        )
    )
    return {"albums": sorted([str(r[0]), r[1], r[2]] for r in rows), "objects": objects}


async def main(limit, label, base_url):
    storage = StorageService()
    rows = []
    async with httpx.AsyncClient(
        base_url=base_url, trust_env=False, timeout=60
    ) as client:
        password = secrets.token_urlsafe(24)
        register = await client.post(
            "/api/v1/auth/register",
            json={
                "name": "PZ07 test owner",
                "email": secrets.token_hex(8) + "@example.com",
                "password": password,
            },
        )
        register.raise_for_status()
        token = register.json()["access_token"]
        Path("/private/log-needles.json").write_text(
            json.dumps([token, password, MARKER.decode()])
        )
        headers = {
            "Authorization": "Bearer " + token,
            "Content-Type": "multipart/form-data; boundary=" + BOUNDARY,
        }

        async def run_case(name, size, streamed, expected):
            before = await snapshot(storage)
            payload = body_of_size(size)
            samples = []
            running = True

            async def monitor():
                while running:
                    samples.append(temporary_files())
                    await asyncio.sleep(0.005)

            async def chunks():
                for start in range(0, len(payload), 65536):
                    yield payload[start : start + 65536]
                    await asyncio.sleep(0.002)

            task = asyncio.create_task(monitor())
            try:
                response = await client.post(
                    "/api/v1/generations",
                    headers=headers,
                    content=chunks() if streamed else payload,
                )
            finally:
                running = False
                await task
            await asyncio.sleep(0.1)
            after = await snapshot(storage)
            unchanged = before == after
            files_after = temporary_files()
            assert response.status_code == expected, (
                name,
                response.status_code,
                response.text[:300],
            )
            assert not files_after, files_after
            request_id = response.headers.get("x-request-id")
            assert request_id
            if expected == 413:
                assert unchanged
                assert response.json()["code"] == "UPLOAD_BODY_LIMIT"
                assert response.json()["request_id"] == request_id
                assert (
                    MARKER.decode() not in response.text and token not in response.text
                )
            else:
                assert len(after["albums"]) == len(before["albums"]) + 1
                assert len(after["objects"]) == len(before["objects"]) + 2
                generation = response.json()["generation_id"]
                for kind in ("face", "body"):
                    key = next(
                        x[0]
                        for x in after["objects"]
                        if f"/{generation}/{kind}.png" in x[0]
                    )
                    data = await storage.download_bytes(key, 1024 * 1024)
                    with Image.open(io.BytesIO(data)) as decoded:
                        assert decoded.format == "PNG" and decoded.size == (32, 32)
            peak = max((x["bytes"] for sample in samples for x in sample), default=0)
            row = dict(
                case=name,
                input_bytes=size,
                transfer="chunked" if streamed else "Content-Length",
                http=response.status_code,
                request_id=request_id,
                state_unchanged=unchanged,
                albums_delta=len(after["albums"]) - len(before["albums"]),
                objects_delta=len(after["objects"]) - len(before["objects"]),
                peak_observed_temp_bytes=peak,
                temporary_fds_after=len(files_after),
                passed=True,
            )
            row["state_before_sha256"] = hashlib.sha256(
                json.dumps(before, sort_keys=True).encode()
            ).hexdigest()
            row["state_after_sha256"] = hashlib.sha256(
                json.dumps(after, sort_keys=True).encode()
            ).hexdigest()
            rows.append(row)
            print(json.dumps(row), flush=True)

        await run_case("below", limit - 1, False, 202)
        await run_case("exact", limit, False, 202)
        await run_case("advertised-excess", limit + 1, False, 413)
        await run_case("streamed-excess", limit + 1, True, 413)

        # Pause a real partial HTTP upload so the staged temporary resource can
        # be observed before disconnect; no downstream parser or test double.
        before = await snapshot(storage)
        reader, writer = await asyncio.open_connection("backend", 8000)
        writer.write(
            (
                "POST /api/v1/generations HTTP/1.1\r\nHost: backend\r\n"
                f"Content-Length: {limit}\r\nConnection: close\r\n\r\n"
            ).encode()
        )
        partial = b"x" * (1280 * 1024)
        writer.write(partial)
        await writer.drain()
        observed = []
        for _ in range(30):
            await asyncio.sleep(0.05)
            observed = temporary_files()
            if sum(x["bytes"] for x in observed) == len(partial):
                break
        assert observed and sum(x["bytes"] for x in observed) == len(partial), observed
        writer.close()
        await writer.wait_closed()
        for _ in range(30):
            await asyncio.sleep(0.05)
            if not temporary_files():
                break
        assert not temporary_files()
        assert before == await snapshot(storage)
        row = dict(
            case="disconnect",
            received_bytes=len(partial),
            paused_temp_files=observed,
            temporary_fds_after=0,
            state_unchanged=True,
            passed=True,
        )
        rows.append(row)
        print(json.dumps(row), flush=True)
        await run_case("valid-after-rejection", limit - 1, False, 202)
        health = await client.get("/health")
        assert health.status_code == 200
    await engine.dispose()
    result = dict(
        recorded_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        limit_bytes=limit,
        label=label,
        base_url=base_url,
        cases=rows,
        health=health.json(),
        passed=True,
    )
    (RESULTS / (label + ".json")).write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--base-url", default="http://backend:8000")
    args = parser.parse_args()
    asyncio.run(main(args.limit, args.label, args.base_url))
