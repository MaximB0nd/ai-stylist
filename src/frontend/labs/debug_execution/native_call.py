"""One real Python -> ctypes -> C -> NASM call for GDB observation."""

import argparse
import ctypes
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from inspect_assets import load_library


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("library")
    parser.add_argument("--length", type=int, default=4)
    parser.add_argument("--byte", type=int, default=10)
    parser.add_argument("--invalid", action="store_true")
    args = parser.parse_args()
    library = load_library(args.library)
    buffer = ctypes.create_string_buffer(b"A\nB\n")
    if not 0 <= args.length <= 4 or not 0 <= args.byte <= 255:
        raise ValueError("Invalid probe arguments")
    pointer = None if args.invalid else ctypes.addressof(buffer)
    length = 1 if args.invalid else args.length
    print(json.dumps({"buffer": pointer, "length": length, "byte": args.byte}), flush=True)
    result = library.frontend_inspect_bytes(pointer, length, args.byte)
    expected = ctypes.c_size_t(-1).value if args.invalid else buffer.raw[:length].count(bytes([args.byte]))
    print(json.dumps({"result": result, "expected": expected, "passed": result == expected}), flush=True)
    assert result == expected


if __name__ == "__main__":
    main()
