"""Real HTTP, PostgreSQL and S3 checks; run only on the dedicated lab project."""

import argparse
import hashlib
import http.cookiejar
import json
import secrets
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

from manage import ROOT, backend_url, compose

STATE = ROOT / "fixture.json"


def request(path, data=None, token=None, client=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(
        backend_url() + path, data=body, headers=headers
    )
    try:
        response = (client or urllib.request.build_opener()).open(req, timeout=15)
    except urllib.error.HTTPError as error:
        response = error
    payload = response.read()
    try:
        payload = json.loads(payload)
    except ValueError:
        payload = payload.decode(errors="replace")
    return response.code, payload


def execute(code):
    try:
        result = compose(
            "exec",
            "-T",
            "backend",
            "python",
            "-c",
            code,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError:
        raise RuntimeError(
            "Laboratory database/S3 operation failed; inspect service logs locally"
        ) from None
    return json.loads(result.stdout)


def login(email):
    password = secrets.token_urlsafe(24)
    code = """
import asyncio,json
from sqlalchemy import select
from app.db.session import AsyncSessionLocal,engine
from app.models.user import User
from app.core.security import hash_password
async def main():
 async with AsyncSessionLocal() as s:
  u=await s.scalar(select(User).where(User.email==EMAIL))
  u.password_hash=await hash_password(PASSWORD)
  await s.commit()
 await engine.dispose()
 print(json.dumps({'updated':True}))
asyncio.run(main())
""".replace("EMAIL", repr(email)).replace("PASSWORD", repr(password))
    execute(code)
    status, result = request(
        "/api/v1/auth/login", {"email": email, "password": password}
    )
    assert status == 200, (status, result)
    return result["access_token"], password


def initial():
    assert not STATE.exists(), "Fixture already exists"
    accounts = []
    for role in ("owner", "admin"):
        email = f"pz08-{role}-{secrets.token_hex(4)}@example.com"
        status, user = request(
            "/api/v1/auth/register",
            {"name": role, "email": email, "password": secrets.token_urlsafe(24)},
        )
        assert status == 201, (status, user)
        accounts.append({"email": email, "id": user["id"]})
    compose(
        "exec",
        "-T",
        "backend",
        "python",
        "-m",
        "app.admin.manage",
        "--email",
        accounts[1]["email"],
    )
    code = """
import asyncio,hashlib,io,json,uuid
from PIL import Image
from app.db.session import AsyncSessionLocal,engine
from app.models.album import Album
from app.models.photo import Photo
from app.services.storage_service import StorageService
async def main():
 storage=StorageService(); photos=[]; hashes={}; album_id=uuid.uuid4()
 for i in range(5):
  out=io.BytesIO(); Image.new('RGB',(32,32),(i*40,80,120)).save(out,format='PNG'); data=out.getvalue()
  key=f'lab-pz05/{album_id}/{i}.png'; await storage.upload_bytes(key,data); hashes[key]=hashlib.sha256(data).hexdigest()
  photos.append(Photo(order_index=i,object_key=key,is_cover=i==0))
 async with AsyncSessionLocal() as session:
  album=Album(id=album_id,user_id=uuid.UUID(OWNER),generation_id=uuid.uuid4(),title='PZ08 seeded album',situation='casual',status='COMPLETED',total_photos=5,photos=photos)
  session.add(album); await session.commit()
 await engine.dispose()
 print(json.dumps({'album_id':str(album_id),'hashes':hashes}))
asyncio.run(main())
""".replace("OWNER", repr(accounts[0]["id"]))
    state = execute(code)
    state["accounts"] = accounts
    STATE.write_text(json.dumps(state, indent=2))
    return check()


def check():
    state = json.loads(STATE.read_text())
    owner_token, owner_password = login(state["accounts"][0]["email"])
    admin_token, admin_password = login(state["accounts"][1]["email"])
    code, album = request("/api/v1/albums/" + state["album_id"], token=owner_token)
    assert code == 200 and len(album["photos"]) == 5, (code, album)
    assert album["id"] == state["album_id"] and album["title"] == "PZ08 seeded album"
    assert album["total_photos"] == 5 and album["situation"] == "casual"
    for photo, expected in zip(album["photos"], state["hashes"].values()):
        data = urllib.request.urlopen(photo["url"], timeout=10).read()
        assert hashlib.sha256(data).hexdigest() == expected
    status, _ = request("/api/v1/albums/" + state["album_id"], token=admin_token)
    assert status == 403
    status, _ = request("/admin/api/snapshot", token=owner_token)
    assert status == 401
    client = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
    )
    status, _ = request(
        "/admin/data/api/sign-in",
        {"username": state["accounts"][0]["email"], "password": owner_password},
        client=client,
    )
    assert status == 401, status
    status, _ = request(
        "/admin/data/api/sign-in",
        {"username": state["accounts"][1]["email"], "password": admin_password},
        client=client,
    )
    assert status == 200, status
    status, _ = request("/admin/api/snapshot", client=client)
    assert status == 200, status
    result = {
        "album_id": state["album_id"],
        "photos": 5,
        "image_hashes_equal": True,
        "owner_read": 200,
        "owner_admin_denied": 401,
        "owner_admin_login_denied": 401,
        "admin_snapshot": 200,
        "admin_foreign_album_denied": 403,
        "expires": urllib.parse.parse_qs(
            urllib.parse.urlparse(album["photos"][0]["url"]).query
        )["X-Amz-Expires"][0],
    }
    print(json.dumps(result, indent=2))
    return result


def faults():
    for service, key in (("minio", "minio"), ("db", "postgresql")):
        assert request("/health")[0] == 200
        compose("stop", service)
        try:
            code, result = request("/health")
            assert code == 503 and result["checks"][key] == "unavailable", (
                code,
                result,
            )
            print(json.dumps({"stopped": service, "http": code, "response": result}))
        finally:
            compose("start", service)
            for _ in range(40):
                try:
                    if request("/health")[0] == 200:
                        break
                except OSError:
                    pass
                time.sleep(1)
            else:
                raise RuntimeError("Dependency did not recover")
        print(json.dumps({"restarted": service, "http": 200}))


def damage():
    state = json.loads(STATE.read_text())
    code = """
import asyncio,json,uuid
from sqlalchemy import delete
from app.db.session import AsyncSessionLocal,engine
from app.models.album import Album
from app.services.storage_service import StorageService
async def main():
 async with AsyncSessionLocal() as s:
  await s.execute(delete(Album).where(Album.id==uuid.UUID(ALBUM))); await s.commit()
 storage=StorageService()
 for key in KEYS: storage.client.remove_object(storage.bucket,key)
 await engine.dispose(); print(json.dumps({'fixture_removed':True}))
asyncio.run(main())
""".replace("ALBUM", repr(state["album_id"])).replace(
        "KEYS", repr(list(state["hashes"]))
    )
    execute(code)
    token, _ = login(state["accounts"][0]["email"])
    assert request("/api/v1/albums/" + state["album_id"], token=token)[0] == 404
    print(
        "Fixture removed: API=404; restore must return same album and five PNG hashes"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["initial", "check", "ttl", "faults", "damage"]
    )
    args = parser.parse_args()
    if args.action == "initial":
        initial()
    elif args.action == "faults":
        faults()
    elif args.action == "damage":
        damage()
    elif args.action == "ttl":
        assert check()["expires"] == "120"
    else:
        check()
