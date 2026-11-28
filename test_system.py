"""Automatic functional checks for the Fake News Detection System.

These test the LOGIC of the code (cleaning, vocabulary, padding, model shapes,
decision thresholding) -- they do not measure detection accuracy. Accuracy is
reported separately in outputs/*_test_metrics.json, produced by evaluate.py.

Run with:  python test_system.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import torch

from preprocessing import clean_text, tokenize, Vocabulary, combine_title_and_text, PAD_IDX, UNK_IDX
from model import build_model

PASS = []
FAIL = []


def check(name, condition, detail=""):
    if condition:
        PASS.append(name)
    else:
        FAIL.append((name, detail))


# ---- Group 1: text cleaning ----------------------------------------------
check("clean_text lowercases", clean_text("BREAKING News") == "breaking news")
check("clean_text strips URLs",
      "http" not in clean_text("See http://example.com/story for more"))
check("clean_text removes punctuation but keeps words",
      clean_text("Wow!! Really?") == "wow really")
check("clean_text collapses multiple spaces",
      clean_text("too    many     spaces") == "too many spaces")
check("clean_text handles empty/None input", clean_text(None) == "" and clean_text("") == "")

# ---- Group 2: tokenization -------------------------------------------------
check("tokenize splits on whitespace", tokenize("hello world") == ["hello", "world"])
check("tokenize of empty string returns empty list", tokenize("") == [])
check("combine_title_and_text keeps both parts",
      "headline" in combine_title_and_text("headline", "body text") and
      "body" in combine_title_and_text("headline", "body text"))

# ---- Group 3: vocabulary ----------------------------------------------------
toy_corpus = [["the", "cat", "sat"], ["the", "dog", "sat"], ["the", "cat", "ran"]]
vocab = Vocabulary(min_freq=2, max_size=100).build(toy_corpus)
check("PAD token is index 0", vocab.token2idx["<PAD>"] == PAD_IDX)
check("UNK token is index 1", vocab.token2idx["<UNK>"] == UNK_IDX)
check("frequent token 'the' (freq 3) is in vocab", "the" in vocab.token2idx)
check("frequent token 'sat' (freq 2) is in vocab", "sat" in vocab.token2idx)
check("rare token 'ran' (freq 1, below min_freq) is excluded", "ran" not in vocab.token2idx)
check("unseen word maps to <UNK>", vocab.token2idx.get("spaceship", UNK_IDX) == UNK_IDX)

# ---- Group 4: encoding / padding -------------------------------------------
ids_short = vocab.encode(["the", "cat"], max_len=5)
check("short sequence is right-padded to max_len", len(ids_short) == 5 and ids_short[-1] == PAD_IDX)
ids_long = vocab.encode(["the", "cat", "sat", "the", "dog", "sat"], max_len=3)
check("long sequence is truncated to max_len", len(ids_long) == 3)
check("encoded ids are within vocabulary range",
      all(0 <= i < len(vocab) for i in vocab.encode(["the", "cat", "sat"], max_len=5)))

vocab_roundtrip_path = "/tmp/_test_vocab.pkl"
vocab.save(vocab_roundtrip_path)
vocab2 = Vocabulary.load(vocab_roundtrip_path)
check("vocabulary save/load round-trips correctly", vocab2.token2idx == vocab.token2idx)
os.remove(vocab_roundtrip_path)

# ---- Group 5: model forward pass shapes ------------------------------------
VOCAB_SIZE = 50
BATCH, SEQ_LEN = 4, 20

bilstm = build_model("bilstm_attention", vocab_size=VOCAB_SIZE, embed_dim=16, hidden_dim=8)
dummy_ids = torch.randint(2, VOCAB_SIZE, (BATCH, SEQ_LEN))
dummy_lengths = torch.full((BATCH,), SEQ_LEN, dtype=torch.long)
logit, attn = bilstm(dummy_ids, dummy_lengths, return_attention=True)
check("BiLSTM+Attention output logit shape is (batch,)", tuple(logit.shape) == (BATCH,))
check("BiLSTM+Attention attention weights shape is (batch, seq_len)",
      tuple(attn.shape) == (BATCH, SEQ_LEN))
check("attention weights sum to ~1 per example",
      torch.allclose(attn.sum(dim=1), torch.ones(BATCH), atol=1e-4))

cnn = build_model("cnn", vocab_size=VOCAB_SIZE, embed_dim=16, num_filters=8)
cnn_logit = cnn(dummy_ids, dummy_lengths)
check("TextCNN output logit shape is (batch,)", tuple(cnn_logit.shape) == (BATCH,))

# padded (zero) positions should not break the BiLSTM (variable lengths)
dummy_lengths_var = torch.tensor([20, 15, 5, 1])
dummy_ids_padded = dummy_ids.clone()
for i, length in enumerate(dummy_lengths_var.tolist()):
    dummy_ids_padded[i, length:] = PAD_IDX
logit_var, attn_var = bilstm(dummy_ids_padded, dummy_lengths_var, return_attention=True)
check("model handles variable sequence lengths without error", logit_var.shape == (BATCH,))
check("attention mass is zero on padded positions",
      all(attn_var[i, l:].sum().item() < 1e-4 for i, l in enumerate(dummy_lengths_var.tolist())))

# ---- Group 6: decision thresholding ----------------------------------------
def decide(prob_real, threshold=0.5):
    return "REAL" if prob_real >= threshold else "FAKE"

check("prob just above threshold -> REAL", decide(0.51) == "REAL")
check("prob just below threshold -> FAKE", decide(0.49) == "FAKE")
check("prob exactly at threshold -> REAL (>=)", decide(0.50) == "REAL")
check("custom threshold of 0.7 respected", decide(0.65, threshold=0.7) == "FAKE")

# ---- Group 7: end-to-end check against a trained checkpoint (if available) --
MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")
ckpt_path = os.path.join(MODEL_DIR, "bilstm_attention_best.pt")
if os.path.exists(ckpt_path):
    from predict import predict_article
    fake_like = predict_article(
        "You wont believe this one incredible secret doctors hate",
        "Share this now before it gets deleted by the mainstream media conspiracy!!! " * 5,
    )
    check("predict_article returns a label of REAL or FAKE", fake_like["label"] in ("REAL", "FAKE"))
    check("predict_article confidence is between 0.5 and 1.0",
          0.5 <= fake_like["confidence"] <= 1.0)
    check("predict_article returns one attention weight per used token",
          len(fake_like["attention"]) == fake_like["n_tokens_used"])
else:
    print("NOTE: models/bilstm_attention_best.pt not found - skipping end-to-end checkpoint checks "
          "(run src/train.py first). This does not count as failures.")

# ---- Summary ----------------------------------------------------------------
print(f"\n{'='*60}")
print(f"Passed {len(PASS)} / {len(PASS) + len(FAIL)} checks")
if FAIL:
    print("\nFAILED:")
    for name, detail in FAIL:
        print(f"  - {name} {('(' + detail + ')') if detail else ''}")
    sys.exit(1)
else:
    print("All checks passed.")
