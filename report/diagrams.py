"""Draw the architecture and workflow diagrams for the report with matplotlib (owner: Wali)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

BUILD = Path(__file__).parent / "_build"
COLORS = {"ui": "#dbe9f4", "flask": "#e3f1e0", "nlu": "#fdf0d0", "ctrl": "#efe3f6", "store": "#f8dcd8", "data": "#eeeeee"}


def box(ax, x, y, w, h, text, kind, size=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=COLORS[kind], ec="#44505a", lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size)


def arrow(ax, a, b, label="", dashed=False, dy=0.12):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="->", color="#33414c", lw=1.2, ls="--" if dashed else "-"))
    if label:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + dy, label, ha="center", fontsize=7.5, color="#33414c",
                bbox=dict(fc="white", ec="none", pad=0.6))


def architecture():
    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.6)
    ax.axis("off")
    box(ax, 0.2, 2.3, 1.6, 1.0, "Browser chat UI\n(templates/, static/)", "ui")
    box(ax, 2.5, 2.3, 1.7, 1.0, "Flask routes\napp.py\n/chat /records /health", "flask")
    box(ax, 5.0, 4.0, 2.0, 1.0, "Interpreter\ninterpretation.py", "nlu")
    box(ax, 7.7, 4.4, 2.0, 0.8, "Qwen3-4B via Ollama\n(optional)", "nlu")
    box(ax, 7.7, 3.3, 2.0, 0.8, "Rule-based interpreter\n(default and fallback)", "nlu")
    box(ax, 5.0, 2.3, 2.0, 1.0, "Dialogue controller\nconversation.py\nclarify, tools, confirm", "ctrl")
    box(ax, 5.0, 0.6, 2.0, 1.0, "Rules + store\nbatches.py", "store")
    box(ax, 7.7, 1.5, 2.0, 0.7, "config/compatibility.json", "data", 8)
    box(ax, 7.7, 0.6, 2.0, 0.7, "data/records.json", "data", 8)
    box(ax, 7.7, -0.4, 2.0, 0.6, "records.audit.jsonl", "data", 8)
    box(ax, 2.5, 0.6, 1.7, 0.8, "Flask session\n(dialogue state)", "data", 8)
    arrow(ax, (1.8, 2.8), (2.5, 2.8), "message")
    arrow(ax, (2.5, 2.6), (1.8, 2.6), "reply", dy=-0.2)
    arrow(ax, (4.2, 3.1), (5.0, 4.3), "text")
    arrow(ax, (7.0, 4.7), (7.7, 4.8), "model", True, dy=0.25)
    arrow(ax, (7.0, 4.1), (7.7, 3.7), "rules", dy=0.2)
    arrow(ax, (5.0, 4.0), (5.5, 3.3), "intent + ids", dy=0.0)
    arrow(ax, (4.2, 2.8), (5.0, 2.8), "Confirm / Cancel", dy=0.17)
    arrow(ax, (6.0, 2.3), (6.0, 1.6), "tool call")
    arrow(ax, (5.0, 2.4), (4.2, 1.3), "state", True)
    arrow(ax, (7.0, 1.3), (7.7, 1.8), "")
    arrow(ax, (7.0, 1.0), (7.7, 0.95), "")
    arrow(ax, (7.0, 0.8), (7.7, -0.1), "")
    ax.text(5, 5.35, "Figure 1. Component diagram: the language layer only proposes an action, Python decides and writes", ha="center", fontsize=9)
    fig.savefig(BUILD / "architecture.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def workflow():
    fig, ax = plt.subplots(figsize=(10, 3.9))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.9)
    ax.axis("off")
    steps = [
        (0.1, 2.5, "1. Operator asks to\nmix / create lot", "ui"),
        (2.1, 2.5, "2. Fill 'those two' from\nsession; need 2+ IDs?", "ctrl"),
        (4.1, 2.5, "3. Store check:\nstatus + matrix", "store"),
        (6.1, 2.5, "4. Save pending IDs,\nstatus pending_approval", "ctrl"),
        (8.1, 2.5, "5. Operator types\nConfirm or Cancel", "ui"),
        (8.1, 0.5, "6. Re-check eligibility\nat Confirm time", "store"),
        (5.6, 0.5, "7. One atomic write:\nlot + consumed sources", "store"),
        (3.1, 0.5, "8. Audit line, status\n'simulated'", "ctrl"),
    ]
    for x, y, t, k in steps:
        box(ax, x, y, 1.8, 0.9, t, k, 8)
    for i in (0, 1, 2, 3):
        arrow(ax, (steps[i][0] + 1.8, steps[i][1] + 0.45), (steps[i + 1][0], steps[i + 1][1] + 0.45))
    arrow(ax, (9.0, 2.5), (9.0, 1.4), "")
    arrow(ax, (8.1, 0.95), (7.4, 0.95))
    arrow(ax, (5.6, 0.95), (4.9, 0.95))
    ax.text(5.1, 2.05, "Blocked at step 2 or 3: reply 'failed' or 'clarification', nothing saved", ha="center", fontsize=8, color="#8c1d16")
    ax.text(1.0, 0.25, "Cancel or any new request: pending proposal dropped", fontsize=8, color="#44505a")
    ax.text(5, 3.9 - 0.05, "Figure 2. Workflow for creating a simulated output lot (approval gate)", ha="center", va="top", fontsize=9)
    fig.savefig(BUILD / "workflow.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


def build():
    BUILD.mkdir(exist_ok=True)
    architecture()
    workflow()


if __name__ == "__main__":
    build()

