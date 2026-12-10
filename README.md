# Group 47 · Textile Recycling Coordinator

A Phase I Conversational AI app for a simulated textile recycling facility. Operators register
intake, manage batch disposition, check mixes, and trace simulated output lots.

## Run locally or in BITS Prayogshala

1. Use Python 3.10 or newer. From this directory, create an environment and install Flask.

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

2. With Ollama installed and its service running, download the pinned model.

   ```bash
   ollama pull qwen3:4b-instruct-2507-q4_K_M
   INTERPRETER=ollama python app.py
   ```

3. Open [http://127.0.0.1:5179](http://127.0.0.1:5179). To try the scripted requests without
   Ollama, run `INTERPRETER=demo python app.py`. If Ollama fails or returns an invalid
   request, the app labels the demo fallback in the chat header. Set `PORT` if 5179 is
   in use. For a hosted lab, use its approved port forwarding or proxy.

The header shows **Qwen3 active** after a successful model reply and **Demo fallback**
if model interpretation fails. Confirmation and cancellation are handled by Python and
do not call the model. Record the active interpreter when collecting evidence.

Environment variables are listed in `.env.example`; `OLLAMA_TIMEOUT` (default 30 s) sets how long
to wait for Ollama before the demo fallback is used. Export the values you need in your shell.
Run a single Flask process so the JSON write lock covers all requests. Use a different
`BATCH_DATA_FILE` to create a fresh demo without losing existing records. A new file includes
synthetic batches T102 (polyester) and T103 (cotton). Session references may reset on restart.
Persisted batches and lots remain available. The default development server listens on localhost.

## Try the full workflow

| Operator message | Expected result |
|---|---|
| Register T101, 100% cotton, 50 kg. | T101 is classified as cotton and available. |
| Can I mix T101 with T102? | Blocked because cotton and polyester are incompatible. |
| Can I mix it with T103? | Mix eligible using T101 from the earlier intake turn. |
| Create an output lot from those two. | Confirmation is requested. |
| Confirm. | LOT-001 is saved as a simulation. T101 and T103 are consumed. |
| Where did that lot come from? | T101 (50 kg) and T103 (30 kg) are shown. |
| Register T104, unknown composition, 10 kg. | T104 is registered on hold. |
| Hold T102 because the inspection is incomplete. | The hold and its reason are saved. |
| Register T106, 20 kg. | Asks only for the fibre percentages; the ID and weight are kept. |
| 100% polyester | T106 is registered without repeating the ID or weight. |
| Trace T101 | Shows that T101 was consumed into LOT-001 (forward trace). |

After a restart, `Trace LOT-001` should still return both source IDs. If approval is
pending, send `Confirm` (or `yes`, `ok`) or `Cancel` (or `no`) as the next message. A different
request clears the pending approval. `Cancel` also abandons an intake that is still missing details.

## Architecture and demo policy

```mermaid
flowchart LR
    UI[Operator chat] -->|POST /chat| Flask[Flask route]
    Flask <-->|Message / intent and fields| Interpreter[Intent interpreter]
    Interpreter <-->|Ollama mode| Qwen[Qwen3 via Ollama]
    Flask <-->|Action, session / result| Controller[Conversation controller]
    Controller -->|Python tool call| Store[Batch rules and store]
    Store <-->|Read or atomic write| Records[(JSON records)]
    Flask -->|Reply and refreshed records| UI
```

The browser posts messages to Flask. Qwen3-4B-Instruct-2507 over Ollama's local JSON API
extracts the intent and fields. The request uses schema-constrained output, temperature zero,
a 4,096-token context, and up to 350 generated tokens. The controller checks explicit
IDs, resolves references against the current session, and runs a Python tool. Python generates
replies from the actual tool outcome and owns all classification, compatibility, and persistence.

- `app.py` and `templates/` / `static/` serve the chat and records views.
- `interpretation.py` calls Ollama and provides the limited demo interpreter.
- `conversation.py` handles references, clarification, tool dispatch, and confirmation.
- `batches.py` owns the batch rules and writes intake and output together in one JSON file.

Positive intake weight (kg or tonnes) and unique IDs are required. Model output is checked against
the message: IDs, weight, percentages, status and reason must all be stated by the operator, and a
field the model invents is discarded so the bot asks for it instead. Identifiers inside a reason or
a supplier name are not treated as batch references. Supplied fibre percentages must total 100%.
Two or more distinct available batches of the same supported pure fibre are eligible. Blends,
unknowns, and other fibres are held. Holds and rejections require reasons. A held batch can
return to available when it meets the policy and a release reason is supplied. Creating a lot
requires confirmation and a fresh eligibility check. The simulation consumes each source batch
in full while preserving its original intake weight. The total input weight is the sum of those
intake weights. It represents material supplied to the simulated process.

The demo policy is for synthetic data. Phase I covers whole batches and one local application
process. It assumes declared fibre composition as input.

## Verify

```bash
python -m unittest discover -s tests -v
```

The suite (`test_workflow`, `test_conversation`, `test_interpretation`, `test_rules`,
`test_traceability`) covers the web routes, conversation context, persistence, compatibility,
JSON error responses, and forward and backward traceability. It
also checks the Ollama request/response integration with a mocked model response. For live
evidence, run the same scenarios against the pinned model in Prayogshala and capture actual
outputs. Record the environment, prompts, package versions, elapsed times, and whether the
reply came from Ollama or the fallback. Suggested measures are correct intent and fields,
blocked incompatible mixes, and exact lineage matches.

## Project ownership

Use these four work areas to plan the remaining implementation and evidence. Add names and
registration numbers after the team agrees on ownership. Credit completed work using actual
files, commit IDs, and demo timestamps.

| Work area | Where to start | Handoff |
|---|---|---|
| Chat and conversation | `app.py`, `conversation.py`, `templates/`, `static/` | Demonstrate clarification, follow-up references and confirmation. |
| Model interpretation | `interpretation.py` | Verify the live Ollama setup in Prayogshala. Compare extracted intents and IDs for alternate phrasings. |
| Classification and compatibility | `batches.py` | Explain the demo policy, show a hold and an incompatible mix, and verify that a hold blocks confirmation. |
| Persistence and lineage | `BatchStore` in `batches.py`, `tests/test_workflow.py` | Verify intake weights, atomic lot creation and a trace after restart. |

Codex assisted with drafting the initial implementation, tests, and documentation.
Record any further meaningful AI use in the report, including what was generated and how
the credited contributors tested and reviewed it.

## Phase I submission checklist

- [ ] Register the four members and coordinator, and document the approved scope and Phase II proposal.
- [ ] Run the app with live Qwen in BITS Prayogshala. Capture its version, model tag, inference
  settings, actual responses, screenshots and transcripts.
- [ ] Record expected and actual outcomes for at least five scenarios and two edge cases.
  Include a multi-turn follow-up, an incompatible pair, and a hold placed before confirmation.
- [ ] Add the four-member evidence matrix with files or functions, commit IDs, and video timestamps.
- [ ] Record the 12–20 minute demonstration. Have each member run and explain their own module,
  and verify that faculty can open the institutional Microsoft Stream link.
- [ ] Submit `Group_47_A1_PhaseI_Report.pdf` and the links in Taxila. Verify evaluator access
  to the GitHub repository and apply the `assignment-1` tag to the submission commit.

The automated tests establish local behavior and use a mock Ollama response. The live
Prayogshala run, report, contribution evidence, and video are pending.
