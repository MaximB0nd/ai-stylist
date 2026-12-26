"""Show actual saved debugger evidence for the six report figures."""

import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]
RESULTS = ROOT / "docs/experiments/frontend-debug-execution/results"


def data(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def pause(mode):
    item = next(p for p in data("browser-debugger.json")["pauses"] if p["mode"] == mode)
    print("Debugger.paused; selected frame: setCurrent; original layout.js")
    for frame in item["frames"]:
        print(f"  {frame['function']} at {frame['url']}:{frame['line']}")
    state = item["state"]
    print(f"sectionId={state['sectionId']} hash={state['hash']} scrollY={state['scrollY']} height={state['height']}")
    for section in state["sections"][:2]:
        print(f"  {section['id']} top={section['top']} scrollMarginTop={section['scrollMarginTop']}")
    if item["entries"]:
        for entry in item["entries"]:
            print(entry)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("section", choices=("defect", "watch", "modes", "function", "abi", "disassembly", "regression"))
    parser.add_argument("mode", nargs="?", choices=("debug", "release"))
    args = parser.parse_args()
    print("MDK01.04 PZ05 SIMONENKO - SAVED ACTUAL PROTOCOL - 2026-12-26")
    print("BEFORE 4229979; fixed product e0db688; tag 0104-pz05-simonenko-v1")
    if args.section == "defect":
        pause("entry")
        print("\nRepeated real browser symptom:")
        for row in data("browser-before.json")["cases"][:3]:
            print(f"{row['expected']} -> {row['current']} pass={row['passed']}")
    elif args.section == "watch":
        print('Conditional breakpoint: hash == "#privacy-section-1" && sectionId != "privacy-section-1"')
        pause("conditional")
    elif args.section == "modes":
        for mode in ("debug", "release"):
            print("\n" + mode.upper())
            log = (RESULTS / f"{mode}-gdb.log").read_text(encoding="utf-8")
            for line in log.splitlines():
                if line.startswith(("#0 ", "#1 ", "available =", "matches =", "No symbol table", "$2 =")):
                    print(line)
            print((RESULTS / f"{mode}-assert.log").read_text(encoding="utf-8"))
    elif args.section == "function":
        print("size_t frontend_count_byte(const unsigned char *buffer, size_t length, unsigned char value);")
        print((ROOT / "src/frontend/native/count_byte.asm").read_text(encoding="utf-8"))
        print("C bridge: matches = frontend_count_byte(buffer, available, value);")
        print("Python utility: library.frontend_inspect_bytes(buffer, len(data), value)")
        print((RESULTS / "assets-cli.log").read_text(encoding="utf-8"))
    elif args.section == "abi":
        for name, length, expected in (("debug-gdb.log", 4, 2), ("changed-length-gdb.log", 1, 0)):
            print(f"\nInput A\\nB\\n; expected rsi={length}, dl=10, rax={expected}")
            text = (RESULTS / name).read_text(encoding="utf-8")
            for line in text.splitlines():
                if re.match(r"^(rdi\s|rsi\s|rdx\s|rsp\s|0x[0-9a-f]+:|\$1 =|\$2 =)", line):
                    print(line)
        print("rbx, rbp, r12-r15 unchanged across each assembly call; see full logs")
    elif args.section == "regression":
        before, after = data("browser-before.json"), data("browser-after.json")
        for old, new in zip(before["cases"], after["cases"]):
            print(f"#{old['repeat']} {old['expected']}: {old['current']} -> {new['current']} pass={new['passed']}")
        print("Test exit codes:", data("browser-regression-exits.json"))
    else:
        for mode in ((args.mode,) if args.mode else ("debug", "release")):
            print("\n" + mode.upper())
            print((RESULTS / f"{mode}-disassembly.log").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
