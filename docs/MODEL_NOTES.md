# Model notes

Owner: Phanindra.

## Interpreter modes

| Mode | Setting | When used |
|---|---|---|
| rule-based | `INTERPRETER=demo` (default) | Always available; also the fallback |
| model | `INTERPRETER=ollama` | When the Ollama server answers and returns a valid, verified result |

## Pinned model settings

| Item | Value |
|---|---|
| Model | `qwen3:4b-instruct-2507-q4_K_M` (Qwen3-4B-Instruct-2507, 4-bit Q4_K_M GGUF) |
| Runtime | Ollama local HTTP API, `/api/chat` |
| Output | JSON schema passed in `format` (see `SCHEMA` in `interpretation.py`) |
| temperature | 0 |
| num_ctx | 4096 |
| num_predict | 350 |
| timeout | `OLLAMA_TIMEOUT`, default 30 s per request |
| batch size | 1 (one message per request) |

## How the model output is checked

1. The reply must be JSON and the intent must be one of the allowed actions.
2. `ids` must be a list of at most 20 strings.
3. Unless the intent is `help`, the ids must equal the identifiers found in the user's message by regex. A model that drops or invents an ID is rejected.
4. `verify_fields` compares the weight, percentages, status and reason with what the message actually says. Anything the operator did not state is set to null, and a reworded reason is replaced by the operator's own words. IDs inside a reason ("because the Q4 audit failed") or a supplier name are ignored.
5. Any failure raises `RuntimeError` and the app uses the rule-based interpreter. The UI badge shows "Fallback".

The model never sees stored records and never writes anything.

## Measurement procedure

```bash
python eval/run_eval.py --repeats 20 --tag local              # rule-based
python eval/run_eval.py --ollama --repeats 20 --tag prayogshala # on the lab machine, if Ollama runs there
```

The script records utterances, intent accuracy, macro-F1, ID exact-match, slot accuracy, how often an out-of-scope request triggered an action, and median/p95 latency per message. Latency for the model is the median of several repeats per utterance. Results are written to `eval/results/`.

Utterance groups: `documented` (examples from the README), `heldout` (paraphrases written after the rules), `outofscope` (should give help), `hard` (natural phrasing we did not write rules for). The hard group is deliberately not tuned for.

## Status of Ollama measurements

<PENDING: fill in after running on Prayogshala. If Ollama cannot be installed there, state that here and in the report, and keep the rule-based numbers as the reported result.>
