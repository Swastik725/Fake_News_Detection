"""Prism API — FastAPI backend for the fake-news style classifier.

Wraps the trained BiLSTM+Attention / TextCNN models (predict.py) behind a
small HTTP contract for the Next.js frontend.
"""
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from predict import predict_article, load_artifacts

MODEL_NAMES = ("bilstm_attention", "cnn")

app = FastAPI(title="Prism API", version="1.0.0")

# Public, read-only inference endpoint with no secrets behind it — open CORS
# is an intentional, documented choice for this project, not an oversight.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class PredictRequest(BaseModel):
    title: str = ""
    body: str
    model: str = "bilstm_attention"
    threshold: float = Field(0.5, ge=0.0, le=1.0)


class PredictResponse(BaseModel):
    label: str
    confidence: float
    prob_real: float
    prob_fake: float
    tokens_used: int
    tokens_total: int
    truncated: bool
    tokens: Optional[List[str]] = None
    attention: Optional[List[float]] = None


@app.on_event("startup")
def warm_up():
    # Load both checkpoints at boot so the first real request isn't slow.
    for name in MODEL_NAMES:
        load_artifacts(name)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    if req.model not in MODEL_NAMES:
        raise HTTPException(400, f"Unknown model '{req.model}'. Choose one of {MODEL_NAMES}.")
    if not req.body or len(req.body.strip()) < 20:
        raise HTTPException(400, "Article body must be at least 20 characters.")

    result = predict_article(req.title, req.body, model_name=req.model, threshold=req.threshold)
    return PredictResponse(
        label=result["label"],
        confidence=result["confidence"],
        prob_real=result["prob_real"],
        prob_fake=result["prob_fake"],
        tokens_used=result["n_tokens_used"],
        tokens_total=result["n_tokens_total"],
        truncated=result["truncated"],
        tokens=result["tokens"],
        attention=result.get("attention"),
    )
