"""Verify the Web opt-in and both Caddy log exclusions using only the tracked example."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

PRODUCTION = Path(__file__).resolve().parents[2] / "ops/production"
FLAG = "GOLDSRCOPS_PUBLIC_PLAY_ACTIONS_WEB_ENABLED"
SETTING = "PublicPlayActions__Enabled"


def check(ok, case):
    if not ok:
        raise RuntimeError(f"Play actions contract failed in {case}")


def verify(root):
    ops = root / "ops/production"
    for name in ("Caddyfile", "compose.yml", "preflight.ps1", "deployment.env.example",
                 "observability/grafana/dashboards/goldsrcops-operations.json"):
        target = ops / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PRODUCTION / name, target)

    fixture = ops / "deployment.env.example"
    proxy = ops / "Caddyfile"
    compose = ops / "compose.yml"
    original = fixture.read_text(encoding="utf-8")
    config = proxy.read_text(encoding="utf-8")
    model = compose.read_text(encoding="utf-8")
    clean = {k: v for k, v in os.environ.items() if not k.upper().startswith(("GOLDSRCOPS_", "COMPOSE_"))}
    clean["NO_COLOR"] = "1"

    def preflight(case, rejection=None, override=None):
        env = clean if override is None else {**clean, FLAG: override}
        result = subprocess.run(["pwsh", "-NoProfile", "-File", str(ops / "preflight.ps1"),
                                 "-EnvironmentFile", str(fixture), "-ContractOnly"],
                                env=env, cwd=root, capture_output=True, timeout=60, encoding="utf-8", errors="replace")
        output = " ".join((result.stderr + " " + result.stdout).split())
        if rejection:
            check(result.returncode != 0 and rejection in output, case)
        else:
            check(result.returncode == 0 and "contract preflight passed" in output, case)

    check(original.splitlines().count(FLAG + "=false") == 1, "example default")
    baseline = None
    for value in (None, "true", "false"):
        fixture.write_text(original.replace(FLAG + "=false", "" if value is None else FLAG + "=" + value), encoding="utf-8")
        preflight(f"opt-in {value}")
        rendered = subprocess.check_output(["docker", "--log-level", "error", "compose", "--env-file", str(fixture),
                                            "-f", str(compose), "--profile", "runtime", "--profile", "operations",
                                            "config", "--format", "json"], env=clean, cwd=root, timeout=30)
        settings = json.loads(rendered)
        check(settings["services"]["web"]["environment"].pop(SETTING) == (value or "false"), "Web value")
        if baseline is None:
            baseline = settings
        check(settings == baseline, "only Web changes")

    preflight("process override", "Public play actions require", "true")
    fixture.write_text(original.replace(FLAG + "=false", FLAG + "=yes"), encoding="utf-8")
    preflight("malformed opt-in", "Public play actions require")
    fixture.write_text(original.replace(FLAG + "=false", FLAG + "=true"), encoding="utf-8")
    for needle in ("log_skip @play_actions", "log_name @play_actions play_actions",
                   "exclude http.log.error.play_actions", " /play/action/"):
        check(config.count(needle) == 1, needle)
        proxy.write_text(config.replace(needle, ""), encoding="utf-8")
        preflight("missing " + needle, "Caddy must omit")
    proxy.write_text(config, encoding="utf-8")
    compose.write_text(model.replace("source: ./Caddyfile", "source: ./unreviewed"), encoding="utf-8")
    preflight("wrong mount", "must mount")
    compose.write_text(model, encoding="utf-8")
    fixture.write_text(original, encoding="utf-8")
    proxy.write_text(config.replace("log_skip @play_actions", ""), encoding="utf-8")
    preflight("stale tabs after rollback", "Caddy must omit")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="play-actions-") as directory:
        verify(Path(directory))
    print("Web opt-in, proxy mount and log exclusions verified.")
