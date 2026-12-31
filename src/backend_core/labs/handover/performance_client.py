"""Measure actual HTTP album requests and the separate server process RSS."""

import argparse
import asyncio
import hashlib
import io
import json
import math
from pathlib import Path
import random
import secrets
import statistics
import time
import uuid

import httpx

FIXTURE = Path("/private/fixture.json")


def p95(values):
    return sorted(values)[math.ceil(0.95 * len(values)) - 1]


async def prepare():
    from PIL import Image
    from app.db.session import AsyncSessionLocal, engine
    from app.models.album import Album
    from app.models.photo import Photo
    from app.services.storage_service import StorageService

    if FIXTURE.exists():
        raise RuntimeError("Fixture exists; reuse it rather than reseeding")
    password = secrets.token_urlsafe(24)
    email = "pz06-" + secrets.token_hex(5) + "@example.com"
    async with httpx.AsyncClient(
        base_url="http://backend:8000", trust_env=False
    ) as http:
        r = await http.post(
            "/api/v1/auth/register",
            json={"name": "PZ06 owner", "email": email, "password": password},
        )
        r.raise_for_status()
        account = r.json()
    storage = StorageService()
    album_id = uuid.uuid4()
    photos, hashes, sizes = [], {}, {}
    for i in range(5):
        raw = random.Random(600 + i).randbytes(512 * 512 * 3)
        data = io.BytesIO()
        Image.frombytes("RGB", (512, 512), raw).save(data, format="PNG")
        payload = data.getvalue()
        key = f"lab-pz06/{album_id}/{i}.png"
        await storage.upload_bytes(key, payload)
        hashes[key] = hashlib.sha256(payload).hexdigest()
        sizes[key] = len(payload)
        photos.append(
            Photo(id=uuid.uuid4(), order_index=i, object_key=key, is_cover=i == 0)
        )
    async with AsyncSessionLocal() as session:
        session.add(
            Album(
                id=album_id,
                user_id=uuid.UUID(account["id"]),
                generation_id=uuid.uuid4(),
                title="PZ06 measured album",
                situation="casual",
                status="COMPLETED",
                total_photos=5,
                photos=photos,
            )
        )
        await session.commit()
    await engine.dispose()
    fixture = dict(
        email=email,
        password=password,
        album_id=str(album_id),
        hashes=hashes,
        sizes=sizes,
        photo_ids=[str(p.id) for p in photos],
    )
    FIXTURE.write_text(json.dumps(fixture))
    print(
        json.dumps({k: v for k, v in fixture.items() if k not in ("email", "password")})
    )


async def measure(label, concurrency):
    fixture = json.loads(FIXTURE.read_text())
    async with httpx.AsyncClient(
        base_url="http://backend:8000",
        trust_env=False,
        timeout=5,
        limits=httpx.Limits(max_connections=40, max_keepalive_connections=40),
    ) as http:
        r = await http.post(
            "/api/v1/auth/login", json={k: fixture[k] for k in ("email", "password")}
        )
        r.raise_for_status()
        headers = {"Authorization": "Bearer " + r.json()["access_token"]}
        rows, samples = [], []
        path = "/api/v1/albums/" + fixture["album_id"]

        async def fetch(index, record=True):
            start = time.perf_counter()
            status = None
            error = None
            correct = False
            try:
                response = await http.get(path, headers=headers)
                status = response.status_code
                if status == 200:
                    body = response.json()
                    correct = (
                        body["id"] == fixture["album_id"]
                        and body["title"] == "PZ06 measured album"
                        and body["total_photos"] == 5
                        and [p["id"] for p in body["photos"]] == fixture["photo_ids"]
                    )
                if not correct:
                    error = "incorrect response"
            except Exception as exc:
                error = type(exc).__name__
            elapsed = (time.perf_counter() - start) * 1000
            if record:
                rows.append(
                    dict(
                        index=index,
                        ms=elapsed,
                        http=status,
                        correct=correct,
                        error=error,
                    )
                )
            return correct

        for i in range(20):
            if not await fetch(i, False):
                raise RuntimeError("Warm-up failed")
        running = True

        async def sample():
            while running:
                lines = Path("/proc/1/status").read_text().splitlines()
                rss = (
                    int(next(s for s in lines if s.startswith("VmRSS:")).split()[1])
                    / 1024
                )
                samples.append({"t": time.perf_counter(), "rss_mib": rss})
                await asyncio.sleep(0.02)

        pending = iter(range(200))

        async def worker():
            for index in pending:
                await fetch(index)

        sampler = asyncio.create_task(sample())
        start = time.perf_counter()
        deadline = False
        try:
            await asyncio.wait_for(
                asyncio.gather(*(worker() for _ in range(concurrency))), 30
            )
        except asyncio.TimeoutError:
            deadline = True
        finally:
            elapsed = time.perf_counter() - start
            running = False
            await sampler
        # A separate unmeasured check of all real S3 objects follows the request interval.
        reply = await http.get(path, headers=headers)
        reply.raise_for_status()
        photos = reply.json()["photos"]
        integrity = True
        for photo, expected in zip(photos, fixture["hashes"].values()):
            url = httpx.URL(photo["url"])
            downloaded = await http.get(
                url.copy_with(host="minio", port=9000),
                headers={"Host": url.netloc.decode()},
            )
            downloaded.raise_for_status()
            integrity &= hashlib.sha256(downloaded.content).hexdigest() == expected
        health = await http.get("/health")
        values = [x["ms"] for x in rows]
        result = dict(
            label=label,
            version=(await http.get("/version")).json(),
            concurrency=concurrency,
            attempts=200,
            completed=len(rows),
            errors=sum(not x["correct"] for x in rows),
            deadline=deadline,
            elapsed_s=elapsed,
            p50_ms=statistics.median(values),
            p95_ms=p95(values),
            min_ms=min(values),
            max_ms=max(values),
            rss_mib=max(x["rss_mib"] for x in samples),
            samples=len(samples),
            successful_rps=sum(x["correct"] for x in rows) / elapsed,
            integrity=bool(integrity),
            health=health.status_code,
            requests=sorted(rows, key=lambda x: x["index"]),
            memory_samples=samples,
        )
        Path("/results", label + ".json").write_text(json.dumps(result, indent=2))
        print(
            json.dumps(
                {
                    k: v
                    for k, v in result.items()
                    if k not in ("requests", "memory_samples")
                },
                indent=2,
            )
        )
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "measure"])
    parser.add_argument("--label", default="run")
    parser.add_argument("--concurrency", type=int, default=1)
    args = parser.parse_args()
    asyncio.run(
        prepare() if args.action == "prepare" else measure(args.label, args.concurrency)
    )
