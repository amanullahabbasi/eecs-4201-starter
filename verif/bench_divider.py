#!/usr/bin/env python3
"""Run checked divider programs and compare total cycles with the Stage 4 baseline."""

import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path


VERIF = Path(__file__).resolve().parent
BASELINE = VERIF / "tests" / "divider_apps" / "baseline_cycles.json"
CYCLES = re.compile(r"^Total Cycles\s*:\s*(\d+)\s*$", re.MULTILINE)
STALLS = re.compile(r"^Stalls\s*:\s*(\d+)\s*$", re.MULTILINE)


def run_program(directory, name):
    command = ["make", "-C", str(VERIF), "sim", f"TEST_DIR={directory}",
               f"TEST={name}", "QUIET_BUILD=1"]
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, check=False)
    cycles = CYCLES.search(result.stdout)
    stalls = STALLS.search(result.stdout)
    if result.returncode or not re.search(r"^Test Passed$", result.stdout, re.MULTILINE):
        print(result.stdout, file=sys.stderr)
        raise RuntimeError(f"{name} failed; benchmark stopped")
    if not cycles or not stalls:
        raise RuntimeError(f"{name} passed without cycle/stall metrics")
    return int(cycles.group(1)), int(stalls.group(1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="write a CSV copy of the results")
    args = parser.parse_args()

    baseline = json.loads(BASELINE.read_text())
    print(f"Baseline commit: {baseline['commit']}", flush=True)
    print(f"{'Program':20} {'Before':>8} {'Now':>8} {'Saved':>8} {'Stalls':>8}", flush=True)
    rows = []
    for program in baseline["programs"]:
        name = program["name"]
        cycles, stalls = run_program(program["directory"], name)
        before = program["cycles"]
        saved = before - cycles
        print(f"{name:20} {before:8d} {cycles:8d} {saved:8d} {stalls:8d}", flush=True)
        rows.append({"program": name, "baseline_cycles": before,
                     "current_cycles": cycles, "cycles_saved": saved,
                     "current_stalls": stalls})

    if args.csv:
        with args.csv.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"CSV: {args.csv}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as error:
        print(f"Benchmark error: {error}", file=sys.stderr)
        sys.exit(1)
