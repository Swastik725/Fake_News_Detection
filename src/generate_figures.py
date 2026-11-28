"""Generates the architecture/workflow diagrams and training-curve plots used in
the project report. Run after training (for the curves) or any time (for the
static architecture/workflow diagrams).
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrow

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")


def _box(ax, x, y, w, h, text, facecolor, fontsize=9):
    box = FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02",
        linewidth=1, edgecolor="#333333", facecolor=facecolor,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
             fontsize=fontsize, wrap=True)


def draw_architecture():
    fig, ax = plt.subplots(figsize=(9, 10.2))
    ax.set_xlim(0, 10)
    ax.axis("off")

    layers = [
        ("INPUT LAYER", "#6c7a89", [
            "Article text pasted by user\n(headline + body)",
            "Article URL\n(best-effort extraction)",
        ]),
        ("PREPROCESSING LAYER", "#dce9d5", [
            "Lowercase, strip URLs\nand punctuation",
            "Whitespace tokenisation",
            "Map tokens to ids with\nthe 30,000-word vocabulary",
        ]),
        ("EMBEDDING + ENCODER LAYER", "#d5e3ec", [
            "Trainable embedding\n(128 dimensions)",
            "Bidirectional LSTM\n(128 hidden units/direction)",
            "Packed variable-length\nsequence handling",
        ]),
        ("ATTENTION + DECISION LAYER", "#f7e6b0", [
            "Additive attention over\nLSTM outputs (per-word weight)",
            "Weighted context vector",
            "Fully-connected classifier\n+ sigmoid -> P(real)",
        ]),
        ("PRESENTATION LAYER", "#f3cfc5", [
            "FAKE / REAL label\n+ confidence",
            "Streamlit interface\n(probability bar, highlights)",
            "Measured test metrics\nshown for transparency",
        ]),
    ]

    layer_h = 4.0
    gap = 0.6
    n = len(layers)
    top = n * layer_h + (n - 1) * gap
    ax.set_ylim(-0.3, top + 0.3)

    y = top - layer_h
    for title, color, boxes in layers:
        _box(ax, 0.3, y, 1.8, layer_h, title, "#9aa5b1", fontsize=9)
        bw = 7.5 / len(boxes)
        for i, b in enumerate(boxes):
            _box(ax, 2.3 + i * bw, y + 0.3, bw - 0.15, layer_h - 0.6, b, color, fontsize=8)
        if y - gap >= 0:
            ax.annotate("", xy=(5, y - 0.05), xytext=(5, y - gap + 0.05),
                        arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.5))
        y -= layer_h + gap

    ax.set_title("Figure 4.1: System Architecture of the Fake News Detection System", fontsize=11, pad=14)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "fig_4_1_architecture.png"), dpi=150)
    plt.close()


def draw_workflow():
    fig, ax = plt.subplots(figsize=(6.5, 11))
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 22)
    ax.axis("off")

    steps = [
        ("START", "#e8e8e8"),
        ("User pastes article text\n(or a URL is fetched)", "#dce9d5"),
        ("Clean text: lowercase,\nremove URLs/punctuation", "#dce9d5"),
        ("Tokenise and map to ids\nusing the saved vocabulary\n(pad/truncate to 400 tokens)", "#dce9d5"),
        ("Embedding layer\n(128-dim, trainable)", "#d5e3ec"),
        ("Bidirectional LSTM\nencodes the sequence", "#d5e3ec"),
        ("Attention layer scores\neach word, builds context vector", "#f7e6b0"),
        ("Fully-connected layer\n+ sigmoid -> P(real)", "#f7e6b0"),
        ("Compare P(real) with the\nuser-adjustable threshold", "#f7e6b0"),
        ("Show label, confidence,\nprobability bars and\nword-attention highlights", "#f3cfc5"),
        ("END", "#e8e8e8"),
    ]

    y = 21
    h = 1.7
    for i, (text, color) in enumerate(steps):
        _box(ax, 0.5, y, 5, h, text, color, fontsize=8.5)
        if i < len(steps) - 1:
            ax.annotate("", xy=(3, y - 0.15), xytext=(3, y),
                        arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.3))
        y -= h + 0.35

    plt.title("Figure 4.2: Workflow Flowchart", fontsize=11, pad=10)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "fig_4_2_workflow.png"), dpi=150)
    plt.close()


def draw_training_curves(model_name, fig_label):
    path = os.path.join(OUTPUT_DIR, f"{model_name}_history.json")
    if not os.path.exists(path):
        print(f"Skipping training curves for {model_name}: {path} not found")
        return
    with open(path) as f:
        data = json.load(f)
    history = data["history"]
    epochs = [h["epoch"] for h in history]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(epochs, [h["train_loss"] for h in history], marker="o", label="train")
    axes[0].plot(epochs, [h["val_loss"] for h in history], marker="o", label="validation")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Loss (BCE)")
    axes[0].set_title("Loss")
    axes[0].legend()

    axes[1].plot(epochs, [h["train_acc"] for h in history], marker="o", label="train")
    axes[1].plot(epochs, [h["val_acc"] for h in history], marker="o", label="validation")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Accuracy")
    axes[1].set_title("Accuracy")
    axes[1].legend()

    fig.suptitle(f"{fig_label}: Training curves - {model_name}")
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, f"{model_name}_training_curves.png"), dpi=150)
    plt.close()


def draw_model_comparison():
    names, accs, f1s, labels = [], [], [], []
    for fname, label in [
        ("tfidf_logreg_test_metrics.json", "TF-IDF +\nLogistic Regression\n(classical ML)"),
        ("cnn_test_metrics.json", "TextCNN\n(deep learning)"),
        ("bilstm_attention_test_metrics.json", "BiLSTM + Attention\n(deep learning)"),
    ]:
        path = os.path.join(OUTPUT_DIR, fname)
        if not os.path.exists(path):
            continue
        with open(path) as f:
            m = json.load(f)
        names.append(m["model"])
        accs.append(m["accuracy"] * 100)
        f1s.append(m["f1"] * 100)
        labels.append(label)

    if not names:
        print("Skipping model comparison figure: no metrics files found")
        return

    x = range(len(names))
    width = 0.35
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar([i - width / 2 for i in x], accs, width, label="Accuracy (%)")
    ax.bar([i + width / 2 for i in x], f1s, width, label="F1-score (%)")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Percent")
    ax.set_title("Figure 7.x: Measured test-set performance by model")
    ax.legend()
    for i, (a, f) in enumerate(zip(accs, f1s)):
        ax.text(i - width / 2, a + 1, f"{a:.1f}", ha="center", fontsize=8)
        ax.text(i + width / 2, f + 1, f"{f:.1f}", ha="center", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(OUTPUT_DIR, "fig_model_comparison.png"), dpi=150)
    plt.close()


if __name__ == "__main__":
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    draw_architecture()
    draw_workflow()
    draw_training_curves("bilstm_attention", "Figure 5.x")
    draw_training_curves("cnn", "Figure 5.y")
    draw_model_comparison()
    print("Figures saved to", OUTPUT_DIR)
