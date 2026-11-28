"""Trains a fake-news text classifier (BiLSTM+Attention or TextCNN) from scratch
on the ISOT-derived fake/real news dataset. No pretrained language model or
pretrained word vectors are used; embeddings are learned during training.

Usage:
    python train.py --model bilstm_attention --epochs 6
    python train.py --model cnn --epochs 6
"""
import argparse
import json
import os
import time

import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from preprocessing import Vocabulary, tokenize, combine_title_and_text
from dataset import NewsDataset
from model import build_model

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "models")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")

MAX_LEN = 400
MIN_FREQ = 3
MAX_VOCAB = 30000


def set_seed(seed=42):
    import random
    import numpy as np
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def load_splits():
    train_df = pd.read_parquet(os.path.join(DATA_DIR, "train.parquet"))
    val_df = pd.read_parquet(os.path.join(DATA_DIR, "validation.parquet"))
    return train_df, val_df


def build_vocab(train_df):
    token_lists = [
        tokenize(combine_title_and_text(t, b))
        for t, b in zip(train_df["title"], train_df["text"])
    ]
    vocab = Vocabulary(min_freq=MIN_FREQ, max_size=MAX_VOCAB).build(token_lists)
    return vocab


def run_epoch(model, loader, device, optimizer=None):
    is_train = optimizer is not None
    model.train() if is_train else model.eval()
    criterion = nn.BCEWithLogitsLoss()

    total_loss, total_correct, total_count = 0.0, 0, 0
    with torch.set_grad_enabled(is_train):
        for batch in loader:
            input_ids = batch["input_ids"].to(device)
            lengths = batch["length"].to(device)
            labels = batch["label"].to(device)

            logits = model(input_ids, lengths)
            loss = criterion(logits, labels)

            if is_train:
                optimizer.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
                optimizer.step()

            preds = (torch.sigmoid(logits) >= 0.5).float()
            total_correct += (preds == labels).sum().item()
            total_count += labels.size(0)
            total_loss += loss.item() * labels.size(0)

    return total_loss / total_count, total_correct / total_count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=["bilstm_attention", "cnn"], default="bilstm_attention")
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--batch_size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--embed_dim", type=int, default=128)
    parser.add_argument("--hidden_dim", type=int, default=128)
    parser.add_argument("--dropout", type=float, default=0.3)
    parser.add_argument("--patience", type=int, default=2)
    args = parser.parse_args()

    set_seed(42)
    os.makedirs(MODEL_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")

    train_df, val_df = load_splits()
    print(f"Train articles: {len(train_df)}, Validation articles: {len(val_df)}")

    vocab_path = os.path.join(MODEL_DIR, "vocab.pkl")
    if os.path.exists(vocab_path):
        vocab = Vocabulary.load(vocab_path)
        print(f"Loaded existing vocabulary ({len(vocab)} tokens)")
    else:
        vocab = build_vocab(train_df)
        vocab.save(vocab_path)
        print(f"Built vocabulary ({len(vocab)} tokens) and saved to {vocab_path}")

    train_ds = NewsDataset(train_df, vocab, max_len=MAX_LEN)
    val_ds = NewsDataset(val_df, vocab, max_len=MAX_LEN)
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=2)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=2)

    model_kwargs = dict(embed_dim=args.embed_dim, dropout=args.dropout)
    if args.model == "bilstm_attention":
        model_kwargs["hidden_dim"] = args.hidden_dim
    model = build_model(args.model, vocab_size=len(vocab), **model_kwargs).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    print(f"Model: {args.model}, trainable parameters: {n_params:,}")

    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr, weight_decay=1e-5)

    history = []
    best_val_acc = 0.0
    epochs_without_improvement = 0
    best_path = os.path.join(MODEL_DIR, f"{args.model}_best.pt")
    start_time = time.time()

    for epoch in range(1, args.epochs + 1):
        epoch_start = time.time()
        train_loss, train_acc = run_epoch(model, train_loader, device, optimizer)
        val_loss, val_acc = run_epoch(model, val_loader, device, optimizer=None)
        epoch_time = time.time() - epoch_start

        print(f"Epoch {epoch}/{args.epochs} | "
              f"train_loss={train_loss:.4f} train_acc={train_acc:.4f} | "
              f"val_loss={val_loss:.4f} val_acc={val_acc:.4f} | "
              f"{epoch_time:.1f}s")

        history.append({
            "epoch": epoch, "train_loss": train_loss, "train_acc": train_acc,
            "val_loss": val_loss, "val_acc": val_acc, "epoch_seconds": epoch_time,
        })

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            epochs_without_improvement = 0
            torch.save({
                "model_state_dict": model.state_dict(),
                "model_name": args.model,
                "vocab_size": len(vocab),
                "model_kwargs": model_kwargs,
                "max_len": MAX_LEN,
                "val_acc": val_acc,
            }, best_path)
            print(f"  -> new best model saved (val_acc={val_acc:.4f})")
        else:
            epochs_without_improvement += 1
            if epochs_without_improvement >= args.patience:
                print(f"Early stopping: no improvement for {args.patience} epochs")
                break

    total_time = time.time() - start_time
    history_path = os.path.join(OUTPUT_DIR, f"{args.model}_history.json")
    with open(history_path, "w") as f:
        json.dump({
            "model": args.model, "history": history, "best_val_acc": best_val_acc,
            "total_training_seconds": total_time, "n_params": n_params,
            "device": str(device),
        }, f, indent=2)
    print(f"Training finished in {total_time:.1f}s. History saved to {history_path}")
    print(f"Best validation accuracy: {best_val_acc:.4f}")


if __name__ == "__main__":
    main()
