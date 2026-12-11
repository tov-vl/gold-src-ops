"""Run the frozen paired-storage fixture set in two independent processes."""
import argparse
import concurrent.futures
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time
from types import ModuleType
import unittest

FIXTURE = str(Path(__file__).with_name("paired-addon-upgrade.py"))
RUN_CASE = re.compile(r"^(test_[A-Za-z0-9_]+) \(([^)]+)\) \.\.\. ok$", re.M)
DURATION = re.compile(r"^\s*([0-9.]+)s\s+test_[A-Za-z0-9_]+ \(([^)]+)\)\s*$", re.M)

def test_names(suite, prefix):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from test_names(test, prefix)
        else:
            yield test.id().removeprefix(prefix)


def discover():
    module = ModuleType("paired_storage_cases")
    module.__dict__.update(runpy.run_path(FIXTURE, run_name=module.__name__))
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    cases = list(test_names(suite, module.__name__ + "."))
    if not cases or len(set(cases)) != len(cases):
        raise ValueError("Expected distinct paired-storage unittest cases")
    return cases

def validate(groups, cases):
    if (len(groups) != 2 or not all(isinstance(group, list) and group for group in groups)
            or sorted(case for group in groups for case in group) != sorted(cases)):
        raise ValueError("Both workers must cover the exact test set once")

def run_group(group):
    start = time.monotonic()
    run = subprocess.run([sys.executable, "-B", FIXTURE, "--durations", "0", *group],
                         capture_output=True, text=True, timeout=300)
    log = run.stdout + run.stderr
    if run.returncode != 0:
        raise RuntimeError(f"Fixture worker exit {run.returncode}\n{log}")
    reported = [case.removeprefix("__main__.") for _, case in RUN_CASE.findall(log)]
    durations = {case.removeprefix("__main__."): float(seconds) for seconds, case in DURATION.findall(log)}
    if sorted(reported) != sorted(group) or set(durations) != set(group):
        raise ValueError("Fixture worker did not report all assigned cases")
    return time.monotonic() - start, durations

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    args = parser.parse_args()
    cases = discover()
    groups = json.loads(args.plan.read_bytes())
    validate(groups, cases)
    start = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run_group, groups))
    total = time.monotonic() - start
    durations = {case: duration for _, recorded in results for case, duration in recorded.items()}
    for case in cases:
        print(f"{case.split('.')[-1]} (__main__.{case}) ... ok")
    print("\nSlowest test durations")
    for case in sorted(durations, key=durations.get, reverse=True):
        print(f"{durations[case]:.3f}s {case.split('.')[-1]} (__main__.{case})")
    print(f"\nRan {len(cases)} tests in {total:.3f}s\n\nOK")
    print("PAIR_WORKERS " + json.dumps([{"seconds": elapsed, "cases": sorted(timed)}
                                        for elapsed, timed in results]))

if __name__ == "__main__":
    main()
