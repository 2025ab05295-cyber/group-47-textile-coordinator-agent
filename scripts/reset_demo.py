"""Reset the demo records to the two seeded batches (T102, T103). Keeps a timestamped backup (owner: Shreya)."""
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from batches import BatchStore  # noqa: E402

path = Path(os.environ.get("BATCH_DATA_FILE", ROOT / "data" / "records.json"))
if path.exists():
    backup = path.with_name(f"{path.stem}.{datetime.now():%Y%m%d-%H%M%S}.bak")
    shutil.copy2(path, backup)
    print(f"Backed up to {backup}")
    path.unlink()
audit = path.with_suffix(".audit.jsonl")
if audit.exists():
    audit.rename(audit.with_name(f"{audit.stem}.{datetime.now():%Y%m%d-%H%M%S}.bak"))
BatchStore(path)
print(f"Fresh demo records written to {path}")
