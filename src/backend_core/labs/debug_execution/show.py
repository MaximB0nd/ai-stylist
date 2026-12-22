"""Display genuine saved logs for the six report figures."""

import argparse
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
OUT = REPO / "docs/experiments/debug-execution/results"


def main(section):
    print("MDK01.04 PZ05 - SAVED ACTUAL DEBUGGER PROTOCOL")
    if section == "defect":
        print((OUT / "python-debugger.log").read_text())
    elif section == "modes":
        for mode in ("debug", "release"):
            print("\n", mode.upper())
            lines = (OUT / (mode + "-abi-8.log")).read_text().splitlines()
            for line in lines:
                if (line.startswith(("#0 ", "#1 ", "#2 ", "available =", "result ="))
                        or "No symbol table" in line):
                    print(line)
            print((OUT / (mode + "-assert.log")).read_text())
    elif section == "abi":
        for length in (8, 7):
            print("\nDEBUG, length =", length)
            lines = (OUT / f"debug-abi-{length}.log").read_text().splitlines()
            for line in lines:
                if line.startswith(("Python buffer", "rdi ", "rsi ", "rax ", "rsp ", "$1 =", "$2 =", "0x7")):
                    print(line)
    else:
        for mode in ("debug", "release"):
            print("\n", mode.upper())
            lines = (OUT / (mode + "-disassembly.log")).read_text().splitlines()
            active = False
            for line in lines:
                if "<inspect_signature>:" in line or "<stylist_check_png>:" in line:
                    active = True
                elif active and not line.strip():
                    active = False
                if active:
                    print(line)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("section", choices=("defect", "modes", "abi", "disassembly"))
    main(parser.parse_args().section)
