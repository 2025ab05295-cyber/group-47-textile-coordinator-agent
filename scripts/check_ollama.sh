#!/usr/bin/env bash
# Check what the Prayogshala machine can run (owner: Wali). Paste the output into evidence/logs/.
echo "== who / python =="; whoami; python3 --version
echo "== resources =="; free -h; nproc; df -h /workspace 2>/dev/null | tail -2
echo "== gpu =="; nvidia-smi 2>&1 | head -5
echo "== ollama binary =="; which ollama && ollama --version || echo "ollama not installed"
echo "== ollama server =="; curl -s --max-time 3 http://127.0.0.1:11434/api/tags || echo "no Ollama server on 11434"
echo
echo "== model pulled? =="; ollama list 2>/dev/null || true
