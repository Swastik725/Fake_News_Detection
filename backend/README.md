---
title: Prism API
emoji: 🔍
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
---

# Prism API

FastAPI backend for Prism, a stylometric fake-news classifier. Wraps a
BiLSTM+Attention and a TextCNN model (both trained from scratch on the ISOT
dataset) behind two endpoints:

- `GET /health` — liveness check.
- `POST /predict` — `{title, body, model, threshold}` → label, probabilities,
  tokens, and (for `bilstm_attention`) per-token attention weights.

Run locally:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Deployed as a Hugging Face Space (Docker SDK) — the YAML front matter above
is what HF reads to build it.
