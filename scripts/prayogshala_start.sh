#!/usr/bin/env bash
# One-shot setup and start on Prayogshala (JupyterLab terminal). Owner: Wali.
# After "git clone", run:  bash scripts/prayogshala_start.sh
set -e
cd "$(dirname "$0")/.."
pip install -r requirements.txt
pip install jupyter-server-proxy
jupyter server extension enable --sys-prefix jupyter_server_proxy || true
echo
echo "If this is the first time, restart JupyterLab using the block in the Prayogshala quick guide, then re-run this script."
echo "Open:  https://<your-lab-id>-8888.proxy.runpod.net/proxy/5179/   (same as the lab URL, with /lab replaced)"
HOST=0.0.0.0 PORT=5179 INTERPRETER="${INTERPRETER:-demo}" python app.py
