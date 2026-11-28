"""Evaluates a trained checkpoint on the held-out test split: accuracy, precision,
recall, F1, confusion matrix and ROC-AUC, with plots saved to outputs/.
"""
import argparse
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import torch
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, roc_auc_score, roc_curve,
)
from torch.utils.data import DataLoader

from preprocessing import Vocabulary
from dataset import NewsDataset
from model import build_model

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "models")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")


def load_checkpoint(path, device):
    ckpt = torch.load(path, map_location=device, weights_only=False)
    model = build_model(ckpt["model_name"], vocab_size=ckpt["vocab_size"], **ckpt["model_kwargs"])
    model.load_state_dict(ckpt["model_state_dict"])
    model.to(device)
    model.eval()
    return model, ckpt


def get_predictions(model, loader, device):
    all_probs, all_labels = [], []
    with torch.no_grad():
        for batch in loader:
            input_ids = batch["input_ids"].to(device)
            lengths = batch["length"].to(device)
            labels = batch["label"]
            logits = model(input_ids, lengths)
            probs = torch.sigmoid(logits).cpu()
            all_probs.extend(probs.tolist())
            all_labels.extend(labels.tolist())
    return all_labels, all_probs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=["bilstm_attention", "cnn"], default="bilstm_attention")
    args = parser.parse_args()

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    vocab = Vocabulary.load(os.path.join(MODEL_DIR, "vocab.pkl"))
    ckpt_path = os.path.join(MODEL_DIR, f"{args.model}_best.pt")
    model, ckpt = load_checkpoint(ckpt_path, device)

    test_df = pd.read_parquet(os.path.join(DATA_DIR, "test.parquet"))
    test_ds = NewsDataset(test_df, vocab, max_len=ckpt["max_len"])
    test_loader = DataLoader(test_ds, batch_size=64, shuffle=False, num_workers=2)

    labels, probs = get_predictions(model, test_loader, device)
    preds = [1 if p >= 0.5 else 0 for p in probs]

    acc = accuracy_score(labels, preds)
    prec = precision_score(labels, preds)
    rec = recall_score(labels, preds)
    f1 = f1_score(labels, preds)
    auc = roc_auc_score(labels, probs)
    cm = confusion_matrix(labels, preds)

    metrics = {
        "model": args.model,
        "test_articles": len(labels),
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "roc_auc": auc,
        "confusion_matrix": cm.tolist(),
        "confusion_matrix_labels": ["fake(0)", "real(1)"],
    }
    metrics_path = os.path.join(OUTPUT_DIR, f"{args.model}_test_metrics.json")
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=2)

    print(json.dumps(metrics, indent=2))

    # confusion matrix plot
    plt.figure(figsize=(5, 4))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=["Fake", "Real"], yticklabels=["Fake", "Real"])
    plt.xlabel("Predicted")
    plt.ylabel("Actual")
    plt.title(f"Confusion Matrix - {args.model} (test set)")
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, f"{args.model}_confusion_matrix.png"), dpi=150)
    plt.close()

    # ROC curve
    fpr, tpr, _ = roc_curve(labels, probs)
    plt.figure(figsize=(5, 4))
    plt.plot(fpr, tpr, label=f"AUC = {auc:.3f}")
    plt.plot([0, 1], [0, 1], linestyle="--", color="gray")
    plt.xlabel("False Positive Rate")
    plt.ylabel("True Positive Rate")
    plt.title(f"ROC Curve - {args.model} (test set)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, f"{args.model}_roc_curve.png"), dpi=150)
    plt.close()

    print(f"Saved metrics to {metrics_path} and plots to {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
