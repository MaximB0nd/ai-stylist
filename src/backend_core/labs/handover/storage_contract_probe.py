"""Check real S3 compatibility and the vendor's bounded CSV record handling."""

import hashlib
import io
import json
from pathlib import Path
import secrets

from minio.error import MinioException, S3Error
from minio.select import CSVInputSerialization, CSVOutputSerialization, SelectRequest

from app.services.storage_service import StorageService


def main():
    storage = StorageService()
    client, bucket = storage.client, storage.bucket
    prefix = "lab-rc3-contract/" + secrets.token_hex(8) + "/"
    keys = [prefix + "small.csv", prefix + "oversize.csv"]
    record = {"operation": "authenticated S3 Select record boundary", "cases": []}
    try:
        for key, payload, expected in (
            (keys[0], b"alpha,7\n", "success"),
            (keys[1], b"x" * (1024 * 1024 + 64) + b"\n", "OverMaxRecordSize"),
        ):
            client.put_object(bucket, key, io.BytesIO(payload), len(payload), content_type="text/csv")
            result = "success"
            selected = b""
            response = None
            try:
                response = client.select_object_content(
                    bucket, key,
                    SelectRequest("SELECT * FROM S3Object", CSVInputSerialization(), CSVOutputSerialization()),
                )
                selected = b"".join(response.stream())
            except S3Error as error:
                result = error.code
            except MinioException as error:
                # The SDK exposes an event-stream error as "code: message".
                result = str(error).partition(":")[0]
            finally:
                if response is not None:
                    response.close()
            if expected == "success":
                assert selected.strip() == b"alpha,7", "Unexpected normal CSV result"
            assert result == expected, (result, expected)
            record["cases"].append({
                "bytes": len(payload), "expected": expected, "actual": result,
                "sha256": hashlib.sha256(payload).hexdigest(), "passed": True,
            })
    finally:
        for key in keys:
            client.remove_object(bucket, key)
    assert not list(client.list_objects(bucket, prefix=prefix))
    record["temporary_objects_removed"] = True
    record["passed"] = True
    Path("/results/storage-contract.json").write_text(json.dumps(record, indent=2))
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
