"""Display excerpts of saved real evidence for the four report screenshots."""

import argparse
import json

from run import EVIDENCE


def load(version):
    return json.loads((EVIDENCE / f"{version}.json").read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("section", choices=("reproduce", "trace", "compare", "diagnostics"))
    section = parser.parse_args().section
    print("MDK01.04 PZ06 - SAVED REAL PROTOCOL - 2026-12-25")
    if section == "reproduce":
        before = load("before")
        print("BEFORE", before["revision"])
        print("POST /api/v1/feedback; authenticated HTTP; real PostgreSQL")
        for name in ("A-overflow", "B-number", "C-normal", "D-negative"):
            rows = [r for r in before["cases"] if r["case"] == name]
            print(f"\n{name}: {rows[0]['input']}")
            print(f"expected={rows[0]['expected']} actual={[r['http'] for r in rows]} "
                  f"DB deltas={[r['feedback_delta'] for r in rows]}")
    elif section == "trace":
        print("BEFORE", load("before")["revision"])
        print("Instrument: sys.settrace; original product handler; real HTTP")
        print((EVIDENCE / "trace.log").read_text(encoding="utf-8"))
    elif section == "compare":
        before, after = load("before"), load("after")
        print("BEFORE", before["revision"])
        print("AFTER ", after["revision"])
        for name in ("A-overflow", "B-number", "C-normal", "D-negative"):
            old = [r for r in before["cases"] if r["case"] == name]
            new = [r for r in after["cases"] if r["case"] == name]
            same = [r["sha256"] for r in old] == [r["sha256"] for r in new]
            print(f"{name}: {[r['http'] for r in old]} -> {[r['http'] for r in new]} "
                  f"same_input_SHA256={same} DB_after={[r['feedback_delta'] for r in new]}")
        print("\n" + (EVIDENCE / "pytest.log").read_text(encoding="utf-8").splitlines()[-1])
    else:
        after = load("after")
        print("AFTER", after["revision"])
        lines = (EVIDENCE / "diagnostics.log").read_text(encoding="utf-8").splitlines()
        for name in ("C-normal", "B-number", "A-overflow"):
            row = next(r for r in after["cases"] if r["case"] == name)
            print(f"\n{name}; HTTP={row['http']}; PostgreSQL delta={row['feedback_delta']}")
            for line in lines:
                if f"request_id={row['request_id']} " in line:
                    print(line)


if __name__ == "__main__":
    main()
