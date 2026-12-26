"""Record actual builds, functional checks, GDB and caller disassembly."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
LAB = Path(__file__).resolve().parent


def run(command, path, check=True):
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    path.write_text("$ " + " ".join(map(str, command)) + "\n" + result.stdout + result.stderr
                    + f"\nexit={result.returncode}\n", encoding="utf-8")
    if check and result.returncode:
        raise RuntimeError(f"Command failed; see {path}")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("build", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    out = args.evidence.resolve()
    out.mkdir(parents=True, exist_ok=True)
    run([sys.executable, str(LAB / "build_native.py"), str(args.build)], out / "build.log")
    spec = importlib.util.spec_from_file_location("inspect_assets", ROOT / "src/frontend/scripts/inspect_assets.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = {"python": platform.python_version(), "platform": platform.platform(), "functional": {}}
    for mode in ("debug", "release"):
        library_path = args.build.resolve() / mode / "libfrontend_assets.so"
        library = module.load_library(library_path)
        cases = [("empty", b"", 10), ("one", b"\n", 10), ("absent", b"AB", 10),
                 ("binary", b"\0x\0", 0), ("changed-byte", b"A\nB\n", 65)]
        for resource in ("public/css/pages/info.css", "public/js/pages/layout.js"):
            cases.append((resource, (ROOT / "src/frontend" / resource).read_bytes(), 10))
        rows = []
        for name, data, value in cases:
            expected = data.count(bytes([value]))
            actual = module.inspect_bytes(library, data, value)
            rows.append({"case": name, "length": len(data), "byte": value, "expected": expected,
                         "actual": actual, "passed": actual == expected,
                         "sha256": hashlib.sha256(data).hexdigest()})
            assert actual == expected
        result["functional"][mode] = rows
        gdb = ["gdb", "-q", "-batch", "-ex", "set pagination off", "-ex", "set breakpoint pending on",
               "-ex", "break frontend_count_byte", "-ex", "run", "-ex", "bt 8", "-ex",
               "info registers rdi rsi rdx rsp rbx rbp r12 r13 r14 r15", "-ex", "x/gx $rsp",
               "-ex", "p/x ((long)$rsp & 15)", "-ex", "x/4bx $rdi", "-ex", "up", "-ex",
               "info locals", "-ex", "down", "-ex", "finish", "-ex", "p/u $rax", "-ex",
               "info registers rbx rbp r12 r13 r14 r15", "-ex", "continue", "--args",
               sys.executable, str(LAB / "native_call.py"), str(library_path)]
        run(gdb, out / f"{mode}-gdb.log")
        if mode == "debug":
            run([*gdb, "--length", "1"], out / "changed-length-gdb.log")
        run(["objdump", "-d", "-S", "-Mintel", "--disassemble=frontend_inspect_bytes", str(library_path)],
            out / f"{mode}-disassembly.log")
        invalid = run([sys.executable, str(LAB / "native_call.py"), str(library_path), "--invalid"],
                      out / f"{mode}-assert.log", check=False)
        result.setdefault("invalid", {})[mode] = {"exit": invalid.returncode,
                                                  "stdout": invalid.stdout, "stderr": invalid.stderr}
    result["tools"] = {tool: subprocess.check_output([tool, "--version"], text=True).splitlines()[0]
                       for tool in ("gcc", "gdb", "nasm", "objdump")}
    (out / "native.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    assert result["invalid"]["debug"]["exit"] == -6
    assert result["invalid"]["release"]["exit"] == 0
    print("Native: 14 functional checks passed; GDB, assertion and disassembly evidence recorded")


if __name__ == "__main__":
    main()
