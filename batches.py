"""Business rules and persistent records for the simulated recycling workflow."""
import json
import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

POLICY_FILE = Path(__file__).parent / "config" / "compatibility.json"
STATUSES = ("AVAILABLE", "ON_HOLD", "REJECTED", "CONSUMED")


class RuleError(ValueError):
    """A request the operator can correct.

    ``field`` names the intake field that was rejected (``ids``, ``weight_kg`` or
    ``composition``), so the conversation can keep the other details and ask again.
    """

    def __init__(self, message, field=None):
        super().__init__(message)
        self.field = field


class StorageError(RuntimeError):
    """The record file could not be read or written. Nothing was changed."""


def load_policy(path=POLICY_FILE):
    """Read the compatibility matrix. A broken policy file must stop the app, not be guessed."""
    try:
        policy = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        policy["pairs"] = {frozenset(pair) for pair in policy["compatible_pairs"]}
        policy["available_classes"] = set(policy["available_classes"])
        policy["blend_fibres"] = set(policy["blend_fibres"])
        policy["blend_tolerance_pct"] = float(policy["blend_tolerance_pct"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise StorageError(f"Compatibility policy {path} is missing or invalid.") from exc
    return policy


POLICY = load_policy()


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def classify(composition):
    """Validate declared fibre percentages and return (classification, fibres)."""
    if not isinstance(composition, dict):
        raise RuleError("Provide fibre names and their percentages.", "composition")
    if not composition:
        return "UNKNOWN", {}
    fibres = {}
    for name, percent in composition.items():
        name = name.strip().lower()
        if not name or type(percent) not in (int, float) or not 0 < percent <= 100:
            raise RuleError("Each fibre needs a name and a percentage greater than 0 and at most 100.", "composition")
        if name in fibres:
            raise RuleError("List each fibre only once.", "composition")
        fibres[name] = percent
    if not math.isclose(sum(fibres.values()), 100, rel_tol=0, abs_tol=1e-6):
        raise RuleError("Fibre percentages must total 100%. Please check the composition.", "composition")
    if len(fibres) == 1:
        fibre = next(iter(fibres))
        return (fibre.upper() if fibre in {"cotton", "polyester"} else "OTHER"), fibres
    if set(fibres) <= POLICY["blend_fibres"]:
        return "BLEND", fibres
    return "OTHER", fibres


def intake(batch_id, weight_kg, composition):
    if not isinstance(batch_id, str) or not re.fullmatch(r"[A-Z][A-Z0-9-]{0,19}", batch_id):
        raise RuleError("Enter a valid batch ID, such as T101.", "ids")
    if type(weight_kg) not in (int, float):
        raise RuleError("Enter a positive intake weight in kg.", "weight_kg")
    try:
        weight_kg = float(weight_kg)
    except OverflowError:
        weight_kg = math.inf
    if not 0 < weight_kg < math.inf:
        raise RuleError("Enter a finite, positive intake weight in kg.", "weight_kg")
    category, fibres = classify(composition)
    status = "AVAILABLE" if category in POLICY["available_classes"] else "ON_HOLD"
    reason = {
        "UNKNOWN": "Fibre composition is unknown.",
        "OTHER": "This fibre is outside the demo compatibility policy.",
    }.get(category)
    now = timestamp()
    return {
        "id": batch_id, "weight_kg": weight_kg, "composition": fibres,
        "classification": category, "status": status, "received_at": now,
        "disposition_history": [{"status": status, "reason": reason, "at": now}],
    }


def seed_records():
    return {
        "batches": {
            "T102": intake("T102", 40, {"polyester": 100}),
            "T103": intake("T103", 30, {"cotton": 100}),
        },
        "output_lots": {},
    }


def get_batch(records, batch_id):
    try:
        return records["batches"][batch_id]
    except KeyError:
        raise RuleError(f"Batch {batch_id} was not found. Please check the ID.") from None


def cotton_share(batch):
    return batch["composition"].get("cotton", 0)


def pair_problem(first, second):
    """Return why two batches cannot be mixed, or None if the matrix allows it."""
    if frozenset((first["classification"], second["classification"])) not in POLICY["pairs"]:
        return "classes"
    if first["classification"] == "BLEND":
        gap = abs(cotton_share(first) - cotton_share(second))
        if gap > POLICY["blend_tolerance_pct"]:
            return f"blend ratios differ by {gap:g} points (limit {POLICY['blend_tolerance_pct']:g})"
    return None


def eligible_batches(records, batch_ids):
    if len(batch_ids) < 2 or len(set(batch_ids)) != len(batch_ids):
        raise RuleError("A mix needs at least two distinct batch IDs.")
    batches = [get_batch(records, batch_id) for batch_id in batch_ids]
    for batch in batches:
        if batch["status"] != "AVAILABLE":
            status = batch["status"].lower().replace("_", " ")
            raise RuleError(f"Batch {batch['id']} is {status} and cannot be mixed.")
    first = batches[0]
    for other in batches[1:]:
        problem = pair_problem(first, other)
        if problem == "classes":
            classes = ", ".join(f"{b['id']} ({b['classification'].lower()})" for b in batches)
            raise RuleError(f"These batches are incompatible under the demo policy: {classes}.")
        if problem:
            raise RuleError(f"{first['id']} and {other['id']} are incompatible under the demo policy: {problem}.")
    return batches


def lot_composition(batches):
    """Weight-averaged fibre percentages of the source batches."""
    total = sum(b["weight_kg"] for b in batches)
    mixed = {}
    for batch in batches:
        for fibre, percent in batch["composition"].items():
            mixed[fibre] = mixed.get(fibre, 0) + percent * batch["weight_kg"] / total
    return {fibre: round(value, 2) for fibre, value in mixed.items()}


class BatchStore:
    """One JSON file accessed by one Flask process, with writes serialized across threads."""

    def __init__(self, path):
        self.path = Path(path)
        self.audit_path = self.path.with_suffix(".audit.jsonl")
        self.lock = Lock()
        if not self.path.exists():
            self._write(seed_records())

    def _read(self):
        try:
            records = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise StorageError("The record file is unavailable or damaged. Nothing was changed.") from exc
        # A file that parses but has the wrong shape is just as unusable as a broken one.
        if not (isinstance(records, dict) and isinstance(records.get("batches"), dict)
                and isinstance(records.get("output_lots"), dict)):
            raise StorageError("The record file is unavailable or damaged. Nothing was changed.")
        return records

    def _write(self, records):
        temporary = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, delete=False) as file:
                temporary = Path(file.name)
                json.dump(records, file, indent=2, allow_nan=False)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self.path)
        except OSError as exc:
            raise StorageError("The record file could not be written. Nothing was changed.") from exc
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)

    def _audit(self, action, **details):
        """Append-only log of committed changes. A logging failure never undoes a saved change."""
        try:
            with self.audit_path.open("a", encoding="utf-8") as file:
                file.write(json.dumps({"at": timestamp(), "action": action, **details}) + "\n")
        except OSError:
            pass

    def overview(self):
        with self.lock:
            return self._read()

    def get(self, batch_id):
        return get_batch(self.overview(), batch_id)

    def list_batches(self, status=None):
        if status is not None and status not in STATUSES:
            raise RuleError("Unknown status filter.")
        batches = list(self.overview()["batches"].values())
        return [b for b in batches if status is None or b["status"] == status]

    def register(self, batch_id, weight_kg, composition):
        batch = intake(batch_id, weight_kg, composition)
        with self.lock:
            records = self._read()
            if batch_id in records["batches"]:
                raise RuleError(f"Batch {batch_id} already exists. Use a unique batch ID.", "ids")
            records["batches"][batch_id] = batch
            self._write(records)
        self._audit("register", batch=batch_id, status=batch["status"])
        return batch

    def check_mix(self, batch_ids):
        return eligible_batches(self.overview(), batch_ids)

    def set_disposition(self, batch_id, status, reason):
        if status not in {"ON_HOLD", "REJECTED", "AVAILABLE"}:
            raise RuleError("Choose hold, reject, or release.")
        if not isinstance(reason, str) or not reason.strip():
            raise RuleError("Please provide a reason for changing the batch disposition.")
        with self.lock:
            records = self._read()
            batch = get_batch(records, batch_id)
            if batch["status"] in {"CONSUMED", "REJECTED"}:
                raise RuleError(f"Batch {batch_id} is {batch['status'].lower()} and cannot change disposition.")
            if status == "AVAILABLE" and batch["classification"] not in POLICY["available_classes"]:
                raise RuleError(f"Batch {batch_id} is outside the demo compatibility policy and cannot be released.")
            batch["status"] = status
            batch["disposition_history"].append({"status": status, "reason": reason.strip(), "at": timestamp()})
            self._write(records)
        self._audit("disposition", batch=batch_id, status=status, reason=reason.strip())
        return batch

    def create_output_lot(self, batch_ids):
        """Recheck and consume the sources in the same transaction as the lot write."""
        with self.lock:
            records = self._read()
            batches = eligible_batches(records, batch_ids)
            total_weight = sum(batch["weight_kg"] for batch in batches)
            if not math.isfinite(total_weight):
                raise RuleError("The combined input weight exceeds the supported numeric range.")
            lot_id = f"LOT-{len(records['output_lots']) + 1:03d}"
            lot = {
                "id": lot_id, "source_batch_ids": batch_ids,
                "classification": batches[0]["classification"],
                "composition": lot_composition(batches),
                "total_input_weight_kg": total_weight,
                "simulated": True, "created_at": timestamp(),
            }
            records["output_lots"][lot_id] = lot
            for batch in batches:
                batch["status"] = "CONSUMED"
                batch["disposition_history"].append({"status": "CONSUMED", "reason": lot_id, "at": lot["created_at"]})
            # Commit the lot and statuses together so traceability survives a failed write.
            self._write(records)
        self._audit("create_lot", lot=lot_id, sources=batch_ids)
        return lot

    def trace_batch(self, batch_id):
        """Forward traceability: the batch and every output lot that consumed it."""
        records = self.overview()
        if batch_id not in records["batches"]:
            raise RuleError(f"No output lot or batch named {batch_id} was found. Please check the ID.")
        lots = [lot for lot in records["output_lots"].values() if batch_id in lot["source_batch_ids"]]
        return records["batches"][batch_id], lots

    def trace(self, lot_id):
        records = self.overview()
        lot = records["output_lots"].get(lot_id)
        if lot is None:
            raise RuleError(f"Output lot {lot_id} was not found. Please check the ID.")
        return lot, [get_batch(records, batch_id) for batch_id in lot["source_batch_ids"]]
