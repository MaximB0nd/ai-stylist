"""Inspect real frontend resource bytes using the coursework native helper."""

import argparse
import ctypes
import json
from pathlib import Path


def load_library(path):
    library = ctypes.CDLL(str(Path(path).resolve()))
    library.frontend_inspect_bytes.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ubyte]
    library.frontend_inspect_bytes.restype = ctypes.c_size_t
    return library


def inspect_bytes(library, data, value=10):
    if not 0 <= value <= 255:
        raise ValueError("Byte must be in 0..255")
    buffer = ctypes.create_string_buffer(data)
    matches = library.frontend_inspect_bytes(buffer, len(data), value)
    if matches == ctypes.c_size_t(-1).value:
        raise ValueError("Native input validation failed")
    return matches


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--library", required=True)
    parser.add_argument("--byte", type=int, default=10)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()
    library = load_library(args.library)
    for name in args.files:
        data = Path(name).read_bytes()
        matches = inspect_bytes(library, data, args.byte)
        assert matches == data.count(bytes([args.byte])), "Native/Python results differ"
        print(json.dumps({"file": name, "bytes": len(data), "byte": args.byte,
                          "matches": matches, "python_equal": True}))


if __name__ == "__main__":
    main()
