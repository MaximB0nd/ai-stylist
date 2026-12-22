"""Exercise the actual Python FFI entry and project normalization path."""

import argparse
import asyncio
import ctypes
import io
import os

from PIL import Image

from app.services.png_native import check_native_png, load_library, normalize_result


def main(path, length, null):
    os.environ["PNG_NATIVE_LIBRARY"] = path
    signature = b"\x89PNG\r\n\x1a\n"
    if null:
        # Deliberate precondition violation to observe assert, not a valid input.
        result = load_library(path).stylist_check_png(None, length)
        print("NULL precondition result:", result, flush=True)
        return
    buffer = ctypes.create_string_buffer(signature)
    print("Python buffer address:", hex(ctypes.addressof(buffer)), "length:", length, flush=True)
    result = load_library(path).stylist_check_png(buffer, length)
    print("Native return:", result, flush=True)
    assert result == (1 if length >= 8 else 0)
    assert not check_native_png(b"NOT_A_PNG", path)
    assert not check_native_png(b"", path)
    payload = io.BytesIO()
    Image.new("RGB", (32, 32), (23, 45, 67)).save(payload, format="PNG")
    normalized = asyncio.run(normalize_result(payload.getvalue()))
    assert normalized.startswith(signature)
    print("Project normalize_result -> ctypes -> C bridge -> assembly: PASS", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("library")
    parser.add_argument("--length", type=int, default=8)
    parser.add_argument("--null", action="store_true")
    args = parser.parse_args()
    main(args.library, args.length, args.null)
