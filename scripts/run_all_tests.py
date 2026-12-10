"""Run every test and evaluation, and keep the logs as evidence (owner: Shreya)."""
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGS = ROOT / "evidence" / "logs"
LOGS.mkdir(parents=True, exist_ok=True)


def clean(text):
    """Keep machine-specific folders (user name, install paths) out of the committed logs."""
    for path, label in ((str(ROOT), "<repo>"), (sys.prefix, "<python-env>"), (sys.base_prefix, "<python>"), (str(Path.home()), "<home>")):
        text = text.replace(path, label)
    return text


def run(name, command):
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    text = clean(f"$ {' '.join(command)}\n{result.stdout}{result.stderr}\nexit code: {result.returncode}\n")
    (LOGS / f"{name}.log").write_text(text, encoding="utf-8")
    print(f"{name}: exit code {result.returncode}")
    return result.returncode


header = f"{datetime.now():%Y-%m-%d %H:%M} | {platform.platform()} | Python {platform.python_version()}"
freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True).stdout
freeze = "\n".join(line for line in freeze.splitlines() if " @ file:" not in line and not line.startswith("-e "))
(LOGS / "environment.txt").write_text(clean(header + "\n" + freeze + "\n"), encoding="utf-8")
codes = [
    run("pytest", [sys.executable, "-m", "pytest", "-v", "--tb=short", "-p", "no:cacheprovider"]),
    run("scenarios", [sys.executable, "scripts/run_scenarios.py"]),
    run("nlu_eval", [sys.executable, "eval/run_eval.py"]),
]
sys.exit(1 if any(codes) else 0)
