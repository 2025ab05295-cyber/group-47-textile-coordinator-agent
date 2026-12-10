# Defects and constraints

Status as of the last run of `scripts/run_all_tests.py`.

| ID | Found in | Problem | Status |
|---|---|---|---|
| D1 | Shared base code | README referred to `.env.example`, which was not in the repository | Fixed: file added |
| D2 | Shared base code | UI used absolute URLs (`/chat`, `/static/...`), which break under the Prayogshala `/proxy/<port>/` path | Fixed: relative URLs, test `test_page_uses_relative_urls_for_the_lab_proxy` |
| D3 | Rules | Every blend was put on hold, so cotton/polyester blends could never be processed | Fixed: compatibility matrix with blend tolerance |
| D4 | Config loading | A policy file saved with a UTF-8 BOM failed to parse | Fixed: read with `utf-8-sig` |
| D5 | Rule-based interpreter | Natural paraphrases such as "put T102 aside" or "what happened to T104" are not understood | Open: 8 of 10 hard utterances. All of them land in the help reply, none triggers an action. The optional model path is the mitigation |
| D6 | Audit log | The log line is written after the data lock is released, so lines from two simultaneous requests could be ordered differently from the writes | Open, low impact: single-process demo |
| D7 | Session | Dialogue context is in the session cookie and is lost when the cookie or the server secret changes. A random secret is generated at every start unless `FLASK_SECRET_KEY` is set | Open: documented |
| D8 | Model path | The Ollama interpreter is covered by mocked tests and the fallback is tested, but the live model has not been measured on Prayogshala | Open until measured (see `docs/MODEL_NOTES.md`) |
| D9 | Quantities | Only whole-batch intake weight is tracked, no partial consumption or yield loss | Open: out of scope for Phase I |
| D10 | Code review | A register request with one missing field threw away the fields already given | Fixed: details kept across turns, only the missing field asked for (`tests/test_conversation.py`) |
| D11 | Code review | Only the exact word "Confirm" approved a lot | Fixed: yes / ok / no also accepted |
| D12 | Code review | The model could return a weight, reason or status the operator never said | Fixed: `verify_fields` drops unstated values (`tests/test_interpretation.py`) |
| D13 | Code review | IDs inside a reason or supplier name were treated as batch IDs | Fixed: reason and supplier text excluded from ID extraction |
| D14 | Code review | No way to ask which lot a batch went into | Fixed: forward trace (`tests/test_traceability.py`) |
| D15 | Code review | A damaged or wrongly shaped record file made `/records` crash | Fixed: JSON 503 reply, shape check in `_read` |

## Known constraints

- One Flask process, one JSON file.
- The compatibility policy is a synthetic demo policy.
- No authentication. Anyone who can reach the port can use the app, so keep it on localhost or behind the lab proxy.
