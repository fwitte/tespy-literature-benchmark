"""Run the benchmark cases, each in its own process.

Every folder with a :code:`tespy_model.py` is a case, grouped by plant
family (the folder above it).

    python run_all.py                       # all cases
    python run_all.py hp21_c3b kalina       # cases whose path contains a pattern
    python run_all.py --jobs 4              # four cases at a time
"""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def cases():
    """Case folders relative to the root, e.g. heat_pumps/hp21_c1a."""
    return sorted(p.parent.relative_to(ROOT).as_posix() for p in ROOT.glob("*/*/tespy_model.py"))


def run_case(name):
    """Run a case with its output in run.log, returns the exit code."""
    # one thread per case, parallel cases would slow each other down otherwise
    env = {**os.environ, "OMP_NUM_THREADS": "1"}
    with open(ROOT / name / "run.log", "w") as log:
        return subprocess.run(
            [sys.executable, str(ROOT / name / "tespy_model.py")], stdout=log, stderr=subprocess.STDOUT, cwd=ROOT, env=env
        ).returncode


def outcome(name, code):
    if code:
        return f"stopped with an error, see {name}/run.log"
    with open(ROOT / name / "results.json") as f:
        result = json.load(f)
    return "converged" if result["converged"] else result["error"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("patterns", nargs="*")
    parser.add_argument("--jobs", type=int, default=1, help="number of cases to run at the same time")
    args = parser.parse_args()
    selected = [n for n in cases() if not args.patterns or any(p in n for p in args.patterns)]
    with ThreadPoolExecutor(args.jobs) as pool:
        for name, code in zip(selected, pool.map(run_case, selected)):
            print(f"{name}: {outcome(name, code)}", flush=True)


if __name__ == "__main__":
    main()
