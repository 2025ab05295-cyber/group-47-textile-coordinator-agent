"""Session context, tool dispatch, and replies based on actual tool results."""

import re


PAIR_REFERENCE = re.compile(r"\b(those two|both|them|these two|that pair|(?:mix|combine)\s+it)\b", re.I)
BATCH_REFERENCE = re.compile(r"\b(it|this batch|that batch)\b", re.I)


def reply(status, message):
    return {"status": status, "message": message}


def reference_ids(message, ids, state, *, pair=False):
    """Fill a contextual reference while keeping explicitly named batches."""
    if pair and not ids and PAIR_REFERENCE.search(message):
        return state.get("last_pair", [])
    if BATCH_REFERENCE.search(message) and state.get("active_batch"):
        if (pair and len(ids) == 1) or (not pair and not ids):
            return [state["active_batch"], *ids]
    return ids


def execute(message, action, state, store):
    """Dispatch an interpreted intent and prepare the reply from the tool result."""
    intent = action["intent"]
    ids = action["ids"]
    if intent == "help":
        return reply("clarification", "Try registering a batch, checking a mix, putting a batch on hold, or tracing an output lot.")
    if intent == "register_batch":
        if not ids or action.get("weight_kg") is None or action.get("composition") is None:
            return reply("clarification", "Please include the batch ID, intake weight in kg, and fibre percentages or say the composition is unknown.")
        if len(ids) != 1:
            return reply("clarification", "Please register one batch at a time.")
        batch = store.register(ids[0], action["weight_kg"], action["composition"])
        state["active_batch"] = batch["id"]
        status = batch["status"].replace("_", " ").lower()
        reason = batch["disposition_history"][-1]["reason"]
        note = f" {reason}" if reason else ""
        return reply("success", f"Batch {batch['id']} registered as {batch['classification'].lower()}. "
                     f"Intake weight: {batch['weight_kg']:g} kg. Status: {status}.{note}")
    if intent == "trace_output_lot":
        if not ids and re.search(r"\b(it|that lot|this lot)\b", message, re.I) and state.get("last_lot"):
            ids = [state["last_lot"]]
        if len(ids) != 1:
            return reply("clarification", "Which output lot should I trace? Enter its ID, such as LOT-001.")
        lot, sources = store.trace(ids[0])
        state["last_lot"] = lot["id"]
        items = ", ".join(f"{source['id']} ({source['weight_kg']:g} kg received)" for source in sources)
        return reply("success", f"{lot['id']} traces back to {items}. "
                     f"Total original input weight: {lot['total_input_weight_kg']:g} kg.")
    if intent == "set_disposition":
        ids = reference_ids(message, ids, state)
        if len(ids) != 1 or not action.get("status") or not action.get("reason"):
            return reply("clarification", "Please specify one batch ID, hold/reject/release, and the reason.")
        batch = store.set_disposition(ids[0], action["status"], action["reason"])
        state["active_batch"] = batch["id"]
        status = batch["status"].replace("_", " ").lower()
        return reply("success", f"Batch {batch['id']} is now {status}. Reason: {batch['disposition_history'][-1]['reason']}")
    ids = reference_ids(message, ids, state, pair=True)
    # A failed or ambiguous mix must not leave an older pair ready for "mix it".
    state.pop("last_pair", None)
    if len(ids) < 2:
        return reply("clarification", "Which batches should I use? Provide at least two distinct batch IDs.")
    if len(ids) > 20:
        return reply("clarification", "Please provide no more than 20 batch IDs per mix.")
    batches = store.check_mix(ids)
    state["last_pair"] = ids
    names = ", ".join(ids)
    if intent == "check_mix":
        fibre = batches[0]["classification"].lower()
        return reply("success", f"Mix eligible: {names} are available {fibre} batches.")
    state["pending"] = ids
    return reply("pending_approval", f"Confirm creation of a simulated output lot from {names}? Type Confirm or Cancel.")


def confirmation(message, state, store):
    """Resolve a confirmation or cancellation against the active proposal."""
    normalized = message.strip().lower().rstrip(".!")
    if normalized not in {"confirm", "cancel"}:
        return None
    ids = state.pop("pending", None)
    if not ids:
        return reply("clarification", "There is no output lot awaiting confirmation.")
    if normalized == "cancel":
        return reply("success", "Output lot creation cancelled.")
    state.pop("last_pair", None)
    lot = store.create_output_lot(ids)
    state["last_lot"] = lot["id"]
    return reply("simulated", f"Simulated output lot {lot['id']} recorded from {', '.join(ids)}. "
                 "Source batches are now consumed, with their original intake weights preserved.")
