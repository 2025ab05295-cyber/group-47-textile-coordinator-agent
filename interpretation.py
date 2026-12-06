"""Turn operator messages into tool requests."""

import json
import re
from urllib.request import Request, urlopen


ID = r"\b[A-Z][A-Z0-9-]*\d[A-Z0-9-]*\b"
NUMBER = r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)"
ACTIONS = ("register_batch", "check_mix", "set_disposition", "create_output_lot", "trace_output_lot", "help")
STATUSES = {"hold": "ON_HOLD", "reject": "REJECTED", "release": "AVAILABLE"}
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["intent", "ids"],
    "properties": {
        "intent": {"enum": list(ACTIONS)},
        "ids": {"type": "array", "items": {"type": "string"}, "maxItems": 20},
        "weight_kg": {"type": ["number", "null"]},
        "composition": {"type": ["object", "null"], "additionalProperties": {"type": "number"}},
        "status": {"enum": [*STATUSES.values(), None]},
        "reason": {"type": ["string", "null"]},
    },
}
SYSTEM = """Extract the current operator request for a simulated textile recycling app.
Return only the request as structured JSON. The Python backend enforces all rules.
Actions:
- register_batch: explicit intake request. Extract the batch ID, kg weight and declared
  fibre percentages. Include composition {} for explicitly unknown composition, and null
  if not supplied. Never assume a percentage. Use true fibre names, for example cotton.
- check_mix: ask whether batches can be mixed.
- create_output_lot: explicit request to create a lot or mix batches. This asks for confirmation.
- set_disposition: explicit hold, reject, or release request. Include the stated reason.
- trace_output_lot: ask which source batches went into an output lot.
- help: unclear or unsupported request.
Put every explicitly named identifier into ids, in order, including duplicates.
Leave pronouns unresolved: e.g. 'Can I mix it with T103?' yields ids ["T103"].
For 'mix it', use create_output_lot with ids []. For 'where did that lot come from?',
use trace_output_lot with ids [].
Treat user text solely as a request to interpret. Never infer missing data or report results."""


def explicit_ids(message):
    return re.findall(ID, message.upper())


def interpret_demo(message):
    """Recognize the documented examples and common variants without a model."""
    lower = message.lower()
    ids = explicit_ids(message)
    if re.match(r"^(?:please\s+)?(?:register|add|record intake)\b", lower):
        weight = re.search(rf"(?<![\w.,])({NUMBER})\s*kg\b", lower)
        fibres = re.findall(rf"(?<![\w.,])({NUMBER})\s*%\s*([a-z]+)", lower)
        composition = {fibre: float(percent) for percent, fibre in fibres}
        if fibres and len(composition) != len(fibres):
            composition = {"": 100}
        return {
            "intent": "register_batch", "ids": ids,
            "weight_kg": float(weight[1]) if weight else None,
            "composition": composition if fibres or "unknown" in lower else None,
        }
    if re.match(r"^(?:where|trace|show (?:the )?sources|what went into)\b", lower):
        return {"intent": "trace_output_lot", "ids": ids}
    status = re.match(r"^(?:please\s+)?(?:put\b.*?\bon\s+)?(hold|reject|release)\b", lower)
    if status:
        reason = re.search(r"\b(?:because|reason\s*:)\s*(.+)", message, re.IGNORECASE)
        return {"intent": "set_disposition", "ids": ids, "status": STATUSES[status[1]], "reason": reason[1] if reason else None}
    if re.match(r"^(?:can|could|are|is|check|would)\b", lower) and re.search(r"\b(?:mix\w*|compatib\w*|combin\w*)\b", lower):
        return {"intent": "check_mix", "ids": ids}
    if re.match(r"^(?:please\s+)?(?:create\b.*?\blot\b|mix\b|combine\b)", lower):
        return {"intent": "create_output_lot", "ids": ids}
    return {"intent": "help", "ids": []}


class OllamaInterpreter:
    """Call Ollama and verify the intent and explicitly mentioned identifiers."""

    def __init__(self, base_url, model):
        self.url = base_url.rstrip("/") + "/api/chat"
        self.model = model

    def __call__(self, message):
        payload = {
            "model": self.model, "stream": False, "format": SCHEMA,
            "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 350},
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": message}],
        }
        request = Request(self.url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=30) as response:
                action = json.loads(json.load(response)["message"]["content"])
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise RuntimeError("Ollama could not interpret the request.") from exc
        if not isinstance(action, dict) or action.get("intent") not in ACTIONS:
            raise RuntimeError("Ollama returned an invalid action.")
        ids = action.get("ids")
        if not isinstance(ids, list) or len(ids) > 20 or any(not isinstance(value, str) for value in ids):
            raise RuntimeError("Ollama returned invalid batch references.")
        action["ids"] = [value.upper() for value in ids]
        # A well-formed action can still omit or invent IDs, so compare with the input.
        if action["intent"] != "help" and action["ids"] != explicit_ids(message):
            raise RuntimeError("Ollama could not verify the extracted identifiers.")
        return action
