"""Shared inference helper used by the Streamlit app and by manual testing.
Loads the trained BiLSTM+Attention checkpoint once and exposes predict_article().
"""
import os

import torch

from preprocessing import Vocabulary, tokenize, combine_title_and_text
from model import build_model

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "models")

_CACHE = {}


def load_artifacts(model_name="bilstm_attention"):
    """Loads (and caches) the vocabulary and trained model."""
    if model_name in _CACHE:
        return _CACHE[model_name]

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    vocab = Vocabulary.load(os.path.join(MODEL_DIR, "vocab.pkl"))

    ckpt_path = os.path.join(MODEL_DIR, f"{model_name}_best.pt")
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    model = build_model(ckpt["model_name"], vocab_size=ckpt["vocab_size"], **ckpt["model_kwargs"])
    model.load_state_dict(ckpt["model_state_dict"])
    model.to(device)
    model.eval()

    artifacts = {"vocab": vocab, "model": model, "device": device, "max_len": ckpt["max_len"],
                 "val_acc": ckpt.get("val_acc")}
    _CACHE[model_name] = artifacts
    return artifacts


def predict_article(title, body, model_name="bilstm_attention", threshold=0.5):
    """Returns a dict with the predicted label, confidence, tokens actually used,
    and (for the attention model) a per-token attention weight for explanation.
    """
    artifacts = load_artifacts(model_name)
    vocab, model, device, max_len = (
        artifacts["vocab"], artifacts["model"], artifacts["device"], artifacts["max_len"]
    )

    combined = combine_title_and_text(title, body)
    tokens = tokenize(combined)
    used_tokens = tokens[:max_len]
    length = max(len(used_tokens), 1)
    ids = vocab.encode(tokens, max_len)

    input_ids = torch.tensor([ids], dtype=torch.long, device=device)
    lengths = torch.tensor([length], dtype=torch.long, device=device)

    with torch.no_grad():
        if model_name == "bilstm_attention":
            logit, attn_weights = model(input_ids, lengths, return_attention=True)
            attn = attn_weights[0, :len(used_tokens)].cpu().tolist()
        else:
            logit = model(input_ids, lengths)
            attn = None
        prob_real = torch.sigmoid(logit).item()

    label = "REAL" if prob_real >= threshold else "FAKE"
    confidence = prob_real if label == "REAL" else 1 - prob_real

    result = {
        "label": label,
        "prob_real": prob_real,
        "prob_fake": 1 - prob_real,
        "confidence": confidence,
        "tokens": used_tokens,
        "n_tokens_used": len(used_tokens),
        "n_tokens_total": len(tokens),
        "truncated": len(tokens) > max_len,
    }
    if attn is not None:
        result["attention"] = attn
    return result
