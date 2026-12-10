"""Optional timings for the disposable player data monitoring smoke."""
from functools import wraps
import json
from pathlib import Path
import subprocess
import sys
import time


class StackProfile:
    def __init__(self, path):
        self.path = Path(path)
        self.spans = []

    def measure(self, kind, operation):
        @wraps(operation)
        def timed(*args, **kwargs):
            caller = sys._getframe(1)
            span = {"kind": kind, "file": Path(caller.f_code.co_filename).name, "line": caller.f_lineno}
            if kind == "docker":
                command = args[0]
                if command == "run" and "-d" in args:
                    command = "run detached"
                elif command == "network":
                    command += " " + args[1]
                span["command"] = command
                image = next((arg for arg in args if isinstance(arg, str) and "@sha256:" in arg), None)
                if image is not None:
                    span["image"] = image
            started = time.monotonic_ns()
            span["startedAtNs"] = time.time_ns()
            span["passed"] = False
            try:
                result = operation(*args, **kwargs)
                span["passed"] = True
                return result
            finally:
                span["endedAtNs"] = time.time_ns()
                span["elapsedNs"] = time.monotonic_ns() - started
                self.spans.append(span)

        return timed

    def write(self):
        stack = self.spans[-1]
        pulls = []
        events_available = False
        try:
            since = str(stack["startedAtNs"] // 1_000_000_000)
            until = str(stack["endedAtNs"] // 1_000_000_000 + 1)
            result = subprocess.run(
                ["docker", "events", "--since", since, "--until", until,
                 "--filter", "type=image", "--filter", "event=pull", "--format", "{{json .}}"],
                check=True, capture_output=True, text=True, encoding="utf-8", timeout=5,
            )
            for line in result.stdout.splitlines():
                event = json.loads(line)
                actor = event["Actor"]
                timestamp = event["timeNano"]
                for span in self.spans:
                    if ("image" in span and span["startedAtNs"] <= timestamp <= span["endedAtNs"]
                            and span["image"].split("@", 1)[1] in actor["ID"]):
                        pulls.append({"image": span["image"], "timeNano": timestamp,
                                      "elapsedNs": timestamp - span["startedAtNs"]})
                        break
            events_available = True
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
            print("Monitoring profile Docker events: " + type(error).__name__, file=sys.stderr)

        evidence = {"spans": self.spans, "pulls": pulls, "dockerEventsAvailable": events_available}
        self.path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
