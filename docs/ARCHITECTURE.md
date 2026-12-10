# Architecture

## High-level view

```mermaid
flowchart LR
    UI[Browser chat UI] -->|POST chat| Route[Flask route app.py]
    Route -->|Confirm / Cancel| Ctrl
    Route -->|other text| NLU[Interpreter interpretation.py]
    NLU -->|rule-based| Rules[Regex rules]
    NLU -->|optional| Model[Qwen3-4B via Ollama]
    Model -.->|error or invalid output| Rules
    NLU -->|intent, ids, fields| Ctrl[Dialogue controller conversation.py]
    Ctrl <-->|session state| Sess[(Flask session cookie)]
    Ctrl -->|tool call| Store[Rules + store batches.py]
    Store <--> Policy[config/compatibility.json]
    Store <--> Json[(data/records.json)]
    Store --> Audit[(records.audit.jsonl)]
    Ctrl -->|status + message| Route
    Route --> UI
    UI -->|GET records, health| Route
```

## User-to-response pipeline

1. The UI sends the message to `chat` (relative URL, so it works behind the Prayogshala proxy).
2. The route checks length and type. Empty, non-text or over 1,000 characters gives HTTP 400.
3. If the text is exactly "confirm" or "cancel", the controller handles it against the pending proposal. The language layer is not called.
4. Otherwise the interpreter returns `{intent, ids, weight_kg, composition, status, reason}`. In model mode the identifiers must match the ones actually typed, otherwise the result is discarded and the rules are used. `verify_fields` then drops any weight, percentage, status or reason that the operator did not actually state, so the bot asks for it instead of using an invented value.
5. The controller fills pronouns from the session (`active_batch`, `last_pair`, `last_lot`), asks a clarification if something is missing, or calls a store method.
6. The store re-validates everything, writes atomically, appends to the audit log and returns the result or raises `RuleError` / `StorageError`.
7. The reply text is built from the real result, with one of five statuses.

## Dialogue state

| Key | Set when | Used for |
|---|---|---|
| `active_batch` | register, hold/release, query | "Hold it because ...", "status of it" |
| `last_pair` | a mix check succeeds | "mix it", "create a lot from those two" |
| `pending` | a lot is proposed | the next Confirm or Cancel |
| `last_lot` | a lot is created or traced | "where did that lot come from" |
| `pending_intake` | a register request is missing a field | "100% cotton" next turn completes it; Cancel drops it |

A failed or ambiguous mix clears `last_pair`, and any new request other than Confirm/Cancel clears `pending`. State is held in the signed Flask session cookie.

## Reply statuses

| Status | Meaning | Example |
|---|---|---|
| `success` | The action ran and was saved (or a read-only answer) | Batch registered |
| `simulated` | A simulated record was written, no real action | LOT-001 created |
| `pending_approval` | Waiting for Confirm or Cancel, nothing saved yet | Lot proposed |
| `failed` | Blocked or errored, nothing changed | Incompatible fibres, file damaged |
| `clarification` | More information needed | Missing weight |

## Module interfaces

| Module | Entry points | Raises |
|---|---|---|
| `interpretation` | `interpret_demo(text) -> dict`, `OllamaInterpreter(url, model)(text) -> dict` | `RuntimeError` (model only) |
| `conversation` | `execute(text, action, state, store)`, `confirmation(text, state, store)`, `reply(status, message)` | `RuleError`, `StorageError` from the store |
| `batches` | `BatchStore.register / check_mix / set_disposition / create_output_lot / trace / trace_batch / get / list_batches / overview` | `RuleError` (operator can fix; `.field` names the rejected intake field), `StorageError` (file problem) |

## Technology decisions

| Choice | Why | Trade-off |
|---|---|---|
| Flask + plain JS | Appendix A stack for Group 47, runs in JupyterLab without Node | Less polished than a frontend framework |
| JSON file with atomic replace and a lock | Simple, readable evidence, no database setup | One process only, no concurrent writers |
| Rule-based interpreter as default | Deterministic, instant, runs on any lab machine | Misses unusual phrasing (see evaluation) |
| Qwen3-4B-Instruct-2507 (Q4_K_M) via Ollama, optional | Small enough for a lab machine, supports JSON-schema output | Needs Ollama and about 2.5 GB; slower |
| Model only extracts fields, Python enforces rules | A wrong model answer cannot change the business outcome | More code than letting the model decide |
| Confirmation outside the model | Approval cannot be talked around | The wording is fixed to Confirm / Cancel |
| JSON policy file | Rules can be changed without touching code | A broken file stops the app, by design |

## Phase II hook points

Material knowledge retrieval would sit beside the interpreter as another tool in `conversation.execute`. Dashboard analytics can read `data/records.json` and the audit log. Supplier traceability would add a `supplier_id` to `intake()` and a store interface in place of the JSON file.
