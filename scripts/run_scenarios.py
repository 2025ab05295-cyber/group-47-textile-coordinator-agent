"""Run the five use cases plus failure cases and save real transcripts (owner: Shreya).

    python scripts/run_scenarios.py [--interpreter demo|ollama]

Output goes to evidence/transcripts/. Each run uses a fresh temporary data file, so the real records are untouched.
"""
import argparse
import platform
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402

USE_CASES = {
    "UC1_register_and_classify": ("Register intake batches and classify them", [
        "Register T101, 100% cotton, 50 kg.",
        "Register T104, unknown composition, 10 kg.",
        "Register T105, 70% cotton and 30% polyester, 15 kg.",
        "Register T106, 20 kg.",
        "100% polyester",
        "What is the status of T104?",
    ]),
    "UC2_block_incompatible_mix": ("Block a mix of incompatible fibres", [
        "Register T101, 100% cotton, 50 kg.",
        "Can I mix T101 with T102?",
        "Mix T101 with T102.",
        "Can I mix T101 with T103?",
    ]),
    "UC3_lot_with_approval_multi_turn": ("Multi-turn: check, approve and create a simulated output lot", [
        "Register T101, 100% cotton, 50 kg.",
        "Can I mix it with T103?",
        "Create an output lot from those two.",
        "yes",
        "Can I mix T101 with T103?",
    ]),
    "UC4_hold_release_and_explain": ("Hold and release a batch with recorded reasons", [
        "Hold T102 because the inspection is incomplete.",
        "Can I mix T102 with T103?",
        "Why is T102 on hold?",
        "Release T102 because inspection completed.",
        "List batches on hold",
        "list all batches",
    ]),
    "UC5_trace_lot_to_sources": ("Trace an output lot back to its intake batches", [
        "Register T101, 100% cotton, 50 kg.",
        "Create an output lot from T101 and T103.",
        "Cancel",
        "Create an output lot from T101 and T103.",
        "Confirm",
        "Where did that lot come from?",
        "RESTART",
        "Trace LOT-001",
        "Trace T101",
    ]),
    "NEG_edge_inputs": ("Negative and edge inputs", [
        "Register T101, 50 kg.",
        "Register T101, 100% cotton, -50 kg.",
        "Register T101, 60% cotton, 50 kg.",
        "Can I mix T103 with T999?",
        "Mix these",
        "Please order 500 kg of cotton from the supplier",
        "Confirm",
        "Hold T102",
    ]),
}


def session(interpreter, turns, data_file, patches=()):
    """Play turns through the Flask test client. 'RESTART' builds a new app on the same file."""
    config = {"TESTING": True, "INTERPRETER": interpreter, "BATCH_DATA_FILE": data_file}
    client = create_app(config).test_client()
    rows = []
    for text in turns:
        if text == "RESTART":
            client = create_app(config).test_client()
            rows.append(("(server restarted, new session, same record file)", None, None, None))
            continue
        result = client.post("/chat", json={"message": text}).get_json()
        rows.append((text, result["status"], result.get("interpreter"), result["message"]))
    return rows, client


def write(path, title, rows, note=""):
    lines = [f"# {title}", "", note, ""] if note else [f"# {title}", ""]
    for text, status, interpreter, message in rows:
        if status is None:
            lines += [f"*{text}*", ""]
            continue
        lines += [f"**Operator:** {text}", "", f"**Assistant** `[{status}]` `[{interpreter}]`: {message}", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def fault_transcript(interpreter, data_file):
    """Failure injection: damaged file, failed write, model down. Shows no false success claims."""
    rows = []
    config = {"TESTING": True, "INTERPRETER": interpreter, "BATCH_DATA_FILE": data_file}
    client = create_app(config).test_client()

    def turn(label, text):
        result = client.post("/chat", json={"message": text}).get_json()
        rows.append((f"{label}: {text}", result["status"], result.get("interpreter"), result["message"]))

    rows.append(("Fault 1: disk write fails while registering", None, None, None))
    with patch("batches.os.replace", side_effect=OSError("disk full")):
        turn("write failure", "Register T101, 100% cotton, 50 kg.")
    turn("after the failure", "What is the status of T101?")
    rows.append(("Fault 2: record file becomes damaged", None, None, None))
    Path(data_file).write_text("{broken", encoding="utf-8")
    turn("damaged file", "List all batches")
    rows.append(("Fault 3: model server unreachable (only meaningful in ollama mode)", None, None, None))
    Path(data_file).unlink()
    fresh = create_app({**config, "INTERPRETER": "ollama"}).test_client()
    with patch("interpretation.urlopen", side_effect=OSError("connection refused")):
        result = fresh.post("/chat", json={"message": "Can I mix T102 and T103?"}).get_json()
    rows.append(("model down: Can I mix T102 and T103?", result["status"], result["interpreter"], result["message"]))
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--interpreter", default="demo", choices=["demo", "ollama"])
    parser.add_argument("--out", default=str(ROOT / "evidence" / "transcripts"))
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    note = f"Generated {stamp} on {platform.platform()}, Python {platform.python_version()}, interpreter `{args.interpreter}`. Fresh record file per run; the data is synthetic."
    summary = []
    for name, (title, turns) in USE_CASES.items():
        with tempfile.TemporaryDirectory() as folder:
            rows, _ = session(args.interpreter, turns, str(Path(folder) / "records.json"))
        write(out / f"{name}.md", title, rows, note)
        summary.append((name, [r[1] for r in rows if r[1]]))
    with tempfile.TemporaryDirectory() as folder:
        rows = fault_transcript(args.interpreter, str(Path(folder) / "records.json"))
    write(out / "FAULT_failure_injection.md", "Failure injection", rows, note)
    summary.append(("FAULT_failure_injection", [r[1] for r in rows if r[1]]))
    for name, statuses in summary:
        print(f"{name}: {', '.join(statuses)}")
    print(f"Transcripts written to {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")


if __name__ == "__main__":
    main()

