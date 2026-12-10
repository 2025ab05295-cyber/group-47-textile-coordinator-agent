# Group 47 - Textile Recycling Coordinator

Conversational AI (S1-26_AIMLCZG521), Assignment 1, Phase I.

A chat assistant for a simulated textile-recycling facility. An operator types requests in plain English. The assistant registers incoming batches, stops incompatible fibres from being mixed, records holds and releases with reasons, creates a simulated output lot after approval, and traces any lot back to the batches it came from.

All data is synthetic. Nothing is sent to an outside service, and no real material or credentials are involved. Every output lot is a simulation and is labelled that way.

## What it does

| Operator says | What happens |
|---|---|
| `Register T101, 100% cotton, 50 kg.` | Batch is stored, classified (cotton / polyester / blend / other / unknown) and set to available or on hold |
| `Can I mix T101 with T102?` | Checked against the compatibility matrix in `config/compatibility.json`; blocked if the fibres do not match |
| `Can I mix it with T103?` | "it" is resolved to the batch from the earlier turn |
| `Hold T102 because the inspection is incomplete.` | Disposition changes, reason saved in the batch history |
| `Create an output lot from those two.` | Asks for approval first. Nothing is saved until `Confirm` |
| `Where did that lot come from?` | Lists the source batches with their original intake weights |
| `What is the status of T101?` / `List batches on hold` / `Why is T102 on hold?` | Read-only questions answered from the stored records |
| `Register T106, 20 kg.` then `100% polyester` | Asks only for the missing fibre percentages; the ID and weight are kept |
| `Trace T101` | Forward trace: which output lot the batch was consumed into |

When a lot is waiting for approval, `Confirm`, `yes` or `ok` approves it and `Cancel` or `no` drops it. A different request also drops it. `Cancel` also abandons a registration that is still missing details. Weights can be given in kg or tonnes.

Every reply carries one of five statuses: `success`, `simulated`, `pending_approval`, `failed`, `clarification`. The assistant says "success" only after the change has been written to disk.

## Architecture

```
Browser UI --POST /chat--> Flask route (app.py)
                              |
                              +--> Confirm/Cancel handled in Python (conversation.py)
                              +--> Interpreter (interpretation.py): rule-based, or Qwen3 via Ollama with fallback
                              +--> Dialogue controller (conversation.py): context, clarification, tool dispatch
                              +--> Rules + JSON store (batches.py, config/compatibility.json)
                                        |--> data/records.json   (batches, output lots, history)
                                        |--> data/records.audit.jsonl (append-only change log)
```

The language layer only decides *what is being asked* (intent, batch IDs, weight, composition). Python decides whether it is allowed and writes the reply from the real result. Model output is checked against the message: IDs, weight, percentages, status and reason must all be stated by the operator. A field the model invents is dropped so the bot asks for it instead. Identifiers inside a reason or a supplier name are not treated as batch references. Full diagrams are in `docs/ARCHITECTURE.md` and the report.

| File | Purpose |
|---|---|
| `app.py` | Flask routes, `/chat`, `/records`, `/health`, JSON error handlers |
| `interpretation.py` | Rule-based interpreter and optional Ollama interpreter |
| `conversation.py` | Session context, clarification, tool dispatch, confirmation |
| `batches.py` | Classification, compatibility rules, persistence, audit log |
| `config/compatibility.json` | Compatibility matrix and blend tolerance |
| `templates/`, `static/` | Web UI |
| `tests/` | 84 automated tests |
| `eval/` | Labelled utterances and the interpreter evaluation script |
| `scripts/` | Scenario runner, test runner, reset, screenshot capture, Prayogshala helpers |
| `evidence/` | Transcripts, logs, screenshots produced by the scripts |
| `docs/` | Architecture, model notes, AI-use disclosure, Prayogshala steps, defects, commit plan |
| `report/` | Report source and the generated PDF |

## Prerequisites

- Python 3.10 or newer
- Flask (see `requirements.txt`). No API keys.
- Optional: [Ollama](https://ollama.com) with the model `qwen3:4b-instruct-2507-q4_K_M` (about 2.5 GB). Without it the app uses the rule-based interpreter.

## Setup and run

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5179. The first start creates `data/records.json` with two synthetic batches, T102 (polyester, 40 kg) and T103 (cotton, 30 kg).

Use the model instead of the rules (optional):

```bash
ollama pull qwen3:4b-instruct-2507-q4_K_M
INTERPRETER=ollama python app.py        # Windows PowerShell: $env:INTERPRETER="ollama"; python app.py
```

If Ollama is down, slower than `OLLAMA_TIMEOUT` (default 30 s) or returns something invalid, the app falls back to the rule-based interpreter and shows "Fallback" in the header. Settings are listed in `.env.example`. Run a single Flask process, because the write lock only covers one process.

### On BITS Prayogshala

See `docs/PRAYOGSHALA.md`. Short version: clone the repo in a JupyterLab terminal, run `bash scripts/prayogshala_start.sh`, then open the lab URL with `/lab` replaced by `/proxy/5179/`.

## Example session (expected output)

```
You:        Register T101, 100% cotton, 50 kg.
Assistant:  [success] Batch T101 registered as cotton. Intake weight: 50 kg. Status: available.
You:        Can I mix it with T103?
Assistant:  [success] Mix eligible: T101, T103 are available cotton batches.
You:        Create an output lot from those two.
Assistant:  [pending_approval] Confirm creation of a simulated output lot from T101, T103? Type Confirm or Cancel.
You:        Confirm.
Assistant:  [simulated] Simulated output lot LOT-001 recorded from T101, T103. ...
You:        Where did that lot come from?
Assistant:  [success] LOT-001 traces back to T101 (50 kg received), T103 (30 kg received). Total original input weight: 80 kg.
```

More in `evidence/transcripts/`.

## Tests and evaluation

```bash
pip install -r requirements-dev.txt
python -m pytest -q                    # all tests
python scripts/run_scenarios.py        # regenerate the transcripts
python eval/run_eval.py                # interpreter accuracy and latency (add --ollama if the model is running)
python scripts/run_all_tests.py        # everything above, with logs saved to evidence/logs/
python scripts/reset_demo.py           # back to the two seeded batches (keeps a backup)
```

Test IDs used in the report: S1-S7 (scenarios), M1-M6 (multi-turn), N1-N8 (negative and edge), F1-F7 (failure injection). `tests/test_conversation.py`, `tests/test_interpretation.py` and `tests/test_traceability.py` cover multi-turn intake, model-field checks and two-way tracing.

## Known limitations

- The rule-based interpreter handles the phrasings we wrote rules for. On the 10 deliberately hard paraphrases in `eval/utterances.json` it gets 2 of 10 right, and every miss ends in the help reply rather than a wrong action.
- The compatibility policy is a synthetic demo policy, not an industry standard.
- Records live in one JSON file used by one process. It is not meant for several servers or heavy concurrent use.
- Session context ("it", "those two") lives in the browser session and resets when the cookie or the server secret changes.
- Quantities are tracked as intake weight only. There is no partial consumption, yield or loss.
- Model results on Prayogshala depend on the lab machine; see the report for what was measured.
- Phase II (not in this phase): material knowledge retrieval, dashboard analytics, supplier/batch traceability integration. The store interface and the audit log are the planned hook points.

## Team ownership

| Member | Reg. No. | Owns |
|---|---|---|
| Wali Haider | 2025AB05295 | `batches.py`, `conversation.py`, `config/`, `tests/test_workflow.py`, Prayogshala run (`scripts/prayogshala_start.sh`, `scripts/check_ollama.sh`, `docs/PRAYOGSHALA.md`), `docs/ARCHITECTURE.md` |
| Kavirayani Shankara Phanindra Sarma | 2025AA05471 | `interpretation.py`, `eval/`, `docs/MODEL_NOTES.md` |
| Pagudala Sai Tarun | 2025AA05408 | `app.py`, `templates/`, `static/`, `README.md`, `.env.example`, `CONTRIBUTIONS.md`, `report/` |
| Shreya Acharya | 2025AB05024 | Testing and review fixes: `tests/test_scenarios.py`, `tests/test_faults.py`, `tests/test_conversation.py`, `tests/test_interpretation.py`, `tests/test_traceability.py`, `tests/test_rules.py`, `tests/test_api.py`, `tests/test_nlu.py`, `scripts/run_*.py`, `scripts/reset_demo.py`, `evidence/` |

Details and commit IDs are in `CONTRIBUTIONS.md`. AI assistance is disclosed in `docs/AI_USAGE.md`.

