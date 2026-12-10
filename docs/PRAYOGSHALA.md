# Running on BITS Prayogshala

Prayogshala is JupyterLab on a Runpod machine. The official quick guide shows Streamlit; our app is Flask, so only the port and the start command change. The guide's proxy step is what makes the app reachable from your browser.

Faculty announcement: run and validate the assignment on Prayogshala and submit screenshots as evidence. Lab help: csislabsupport@wilp.bits-pilani.ac.in.

## Steps

1. Open https://prayogshala.bits-pilani.ac.in/dashboard and start JupyterLab.
2. File > New > Terminal.
3. Clone and install:
   ```bash
   git clone https://github.com/2025ab05295-cyber/group-47-textile-coordinator-agent.git group47
   cd group47
   pip install -r requirements.txt
   pip install jupyter-server-proxy
   jupyter server extension enable --sys-prefix jupyter_server_proxy
   ```
4. Restart JupyterLab with the restart block from the quick guide (only needed once after enabling the proxy), then reopen the lab.
5. Open a new terminal and start the app:
   ```bash
   cd group47
   HOST=0.0.0.0 PORT=5179 python app.py        # or: bash scripts/prayogshala_start.sh
   ```
6. In the browser, take the lab URL, remove `/lab`, add `/proxy/5179/`:
   `https://<your-lab-id>-8888.proxy.runpod.net/proxy/5179/`
   (keep the trailing slash; the page adds it if you forget).

## Is Ollama there?

Run `bash scripts/check_ollama.sh` and save the output as `evidence/logs/prayogshala_environment.txt`.

- If `which ollama` finds it and `curl http://127.0.0.1:11434/api/tags` answers, run `ollama pull qwen3:4b-instruct-2507-q4_K_M`, start the app with `INTERPRETER=ollama`, and run `python eval/run_eval.py --ollama --tag prayogshala`.
- If it is not installed, try the official installer once (`curl -fsSL https://ollama.com/install.sh | sh`, then `ollama serve &`). If that is blocked or the machine has too little RAM, do not spend more time. Run in the default rule-based mode and say so in the report. The brief does not require a model.

## Screenshots to capture (name them exactly)

Save into `evidence/screenshots/`. The report builder picks them up.

| File | What it must show |
|---|---|
| `prayogshala_01_terminal_start.png` | Terminal with `git clone`, `pip install`, app started, and the Python version |
| `prayogshala_02_ui_in_browser.png` | The UI open on the `.../proxy/5179/` address, with the full URL visible |
| `prayogshala_03_blocked_and_context.png` | Register, blocked mix, and the "mix it with T103" context turn |
| `prayogshala_04_approval_and_lot.png` | Pending approval, Confirm, simulated lot, trace |
| `prayogshala_05_pytest.png` | Terminal with `python -m pytest -q` passing |
| `prayogshala_06_environment.png` | Output of `scripts/check_ollama.sh` |

Add a `prayogshala_07_ollama.png` only if the model really ran there.
