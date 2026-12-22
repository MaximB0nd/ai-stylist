"""Record real Python/GDB sessions; do not manufacture debugger observations."""

import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import pdb
import platform
import resource
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path("/work")
LAB = ROOT / "src/backend_core/labs/debug_execution"
NATIVE = ROOT / "src/backend_core/native"
OUT = ROOT / "docs/experiments/debug-execution/results"
BUILD = Path("/tmp/pz05-build")
ORIGINAL = "422997977b02c4298c2d4a6bdd88e17bf3f32bea"


def call(args, log, *, expected=0, environment=None):
    result = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=environment)
    text = "$ " + " ".join(str(x) for x in args) + "\n" + result.stdout + f"\nexit={result.returncode}\n"
    (OUT / log).write_text(text)
    print(log, "exit=", result.returncode, flush=True)
    assert result.returncode == expected, text[-2000:]
    return result


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    OUT.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(exist_ok=True)
    # This file contains the ORIGINAL guards, extracted without repairing them.
    old = subprocess.check_output(["git", "-c", "safe.directory=/work", "show",
                                   ORIGINAL + ":src/backend_core/app/services/generation_results.py"], text=True)
    tree = ast.parse(old)
    target = next(x for x in tree.body if isinstance(x, ast.AsyncFunctionDef) and x.name == "_store_results_owned")
    block = next(x for x in target.body if isinstance(x, ast.Try))
    guards = [x for x in block.body if isinstance(x, ast.If)]
    # Retain ALL original pre-download guards; bind metadata rather than mocking I/O.
    code = "def validate(results, expected_count):\n    job_status='COMPLETED'\n    delivery_status='AVAILABLE'\n    job_uuid='fixture'\n"
    code += "\n".join("    " + line for guard in guards for line in ast.unparse(guard).splitlines())
    code += "\n    return True\n"
    baseline = BUILD / "original_guards.py"
    baseline.write_text(code)
    (OUT / "original_guards.py").write_text(code)
    spec = importlib.util.spec_from_file_location("original_guards", baseline)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    from app.services.delivery_validation import validate_result_indices
    cases = []
    for iteration in range(3):
        for indices in ([0, 1], [1, 2], [0, 2]):
            data = [{"order_index": i} for i in indices]
            before = module.validate(data, 2)
            try:
                validate_result_indices(data, 2)
                after = True
            except ValueError:
                after = False
            cases.append(dict(iteration=iteration+1, indices=indices, before_accept=before,
                              after_accept=after, expected_accept=indices == [0, 1]))
    assert all(x["after_accept"] == x["expected_accept"] for x in cases)
    (OUT / "regression.json").write_text(json.dumps(cases, indent=2))
    for version in ("before", "after"):
        # The same assertion differentiates the two versions.
        script = (f"import sys; sys.path.insert(0,{str(BUILD)!r}); from original_guards import validate; "
                  "assert validate([{'order_index':1},{'order_index':2}],2) is False") if version == "before" else (
                  "from app.services.delivery_validation import validate_result_indices; accepted=True\n"
                  "try: validate_result_indices([{'order_index':1},{'order_index':2}],2)\n"
                  "except ValueError: accepted=False\nassert accepted is False")
        call([sys.executable, "-c", script], f"regression-{version}.log", expected=1 if version == "before" else 0)
    with (OUT / "python-debugger.log").open("w") as stream:
        debugger = pdb.Pdb(stdout=stream, nosigint=True)
        debugger.set_break(str(baseline), 5, cond="results[0]['order_index'] == 1")
        debugger.set_break(str(baseline), len(code.splitlines()),
                            cond="sorted(x['order_index'] for x in results) != list(range(expected_count))")
        debugger.cmdqueue = ["continue", "where", "args", "p [x['order_index'] for x in results]",
                            "p expected_count", "p len(results)", "continue", "where", "list", "args",
                            "p sorted(x['order_index'] for x in results) == list(range(expected_count))", "continue"]
        debugger.runcall(module.validate, [{"order_index": 1}, {"order_index": 2}], 2)
    for mode, flags in (("debug", ["-O0", "-g"]), ("release", ["-O2", "-g", "-DNDEBUG"])):
        obj = BUILD / (mode + ".o")
        library = BUILD / (mode + ".so")
        call(["nasm", "-f", "elf64", "-g", "-F", "dwarf", str(NATIVE / "png_signature.asm"), "-o", str(obj)], mode + "-assemble.log")
        call(["gcc", *flags, "-Wall", "-Wextra", "-Werror", "-fPIC", "-shared", str(NATIVE / "png_bridge.c"), str(obj), "-o", str(library)], mode + "-build.log")
        for length in (8, 7):
            call([sys.executable, str(LAB / "abi_driver.py"), str(library), "--length", str(length)], f"{mode}-normal-{length}.log")
            commands = ["set pagination off", "set breakpoint pending on", "break stylist_is_png", "run",
                        "info registers rdi rsi rdx rax rsp rbx rbp r12 r13 r14 r15",
                        "p/x ((unsigned long)$rsp & 15)", "x/gx $rsp", "x/8bx $rdi", "bt",
                        "frame 1", "info locals", "frame 0", "finish", "p/d $eax", "info registers rax rsp",
                        "info registers rbx rbp r12 r13 r14 r15", "quit"]
            gdb = ["gdb", "-q", "-batch"]
            for command in commands:
                gdb += ["-ex", command]
            gdb += ["--args", sys.executable, str(LAB / "abi_driver.py"), str(library), "--length", str(length)]
            call(gdb, f"{mode}-abi-{length}.log")
        # Assert is probed on the SAME invalid precondition in both modes.
        response = subprocess.run([sys.executable, str(LAB / "abi_driver.py"), str(library), "--length", "8", "--null"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (OUT / (mode + "-assert.log")).write_text(response.stdout + f"\nexit={response.returncode}\n")
        assert (response.returncode != 0) if mode == "debug" else (response.returncode == 0)
        call(["objdump", "-d", "-S", "-M", "intel", str(library)], mode + "-disassembly.log")
    versions = {}
    for name in ("gcc", "gdb", "nasm"):
        versions[name] = subprocess.check_output([name, "--version"], text=True).splitlines()[0]
    versions.update(python=sys.version.split()[0], platform=platform.platform(), architecture=platform.machine(),
                    baseline=ORIGINAL, source_sha256=hashlib.sha256(old.encode()).hexdigest(),
                    recorded_utc=datetime.now(timezone.utc).isoformat())
    (OUT / "environment.json").write_text(json.dumps(versions, indent=2))
    print("Recorded actual sessions. R1 unknown-cause prerequisite remains a separate limitation.")


if __name__ == "__main__":
    main()
