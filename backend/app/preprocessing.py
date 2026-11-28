"""Text cleaning, tokenization and vocabulary building for the fake news classifier."""
import re
import json
import pickle
from collections import Counter

PAD_TOKEN = "<PAD>"
UNK_TOKEN = "<UNK>"
PAD_IDX = 0
UNK_IDX = 1

URL_RE = re.compile(r"https?://\S+|www\.\S+")
NON_ALPHA_RE = re.compile(r"[^a-z0-9\s']")
MULTI_SPACE_RE = re.compile(r"\s+")


def clean_text(text):
    """Lowercase, strip URLs and non-alphanumeric characters, collapse whitespace."""
    if text is None:
        return ""
    text = text.lower()
    text = URL_RE.sub(" ", text)
    text = NON_ALPHA_RE.sub(" ", text)
    text = MULTI_SPACE_RE.sub(" ", text).strip()
    return text


def tokenize(text):
    """Whitespace tokenization on already-cleaned text."""
    cleaned = clean_text(text)
    if not cleaned:
        return []
    return cleaned.split(" ")


class Vocabulary:
    """Maps tokens to integer ids. Index 0 is reserved for padding, 1 for unknown words."""

    def __init__(self, min_freq=2, max_size=30000):
        self.min_freq = min_freq
        self.max_size = max_size
        self.token2idx = {PAD_TOKEN: PAD_IDX, UNK_TOKEN: UNK_IDX}
        self.idx2token = {PAD_IDX: PAD_TOKEN, UNK_IDX: UNK_TOKEN}

    def build(self, list_of_token_lists):
        counter = Counter()
        for tokens in list_of_token_lists:
            counter.update(tokens)
        # keep the most frequent tokens that meet the minimum frequency
        most_common = [
            (tok, freq) for tok, freq in counter.most_common()
            if freq >= self.min_freq
        ][: self.max_size - 2]  # leave room for PAD and UNK
        for tok, _freq in most_common:
            idx = len(self.token2idx)
            self.token2idx[tok] = idx
            self.idx2token[idx] = tok
        return self

    def encode(self, tokens, max_len):
        ids = [self.token2idx.get(tok, UNK_IDX) for tok in tokens[:max_len]]
        if len(ids) < max_len:
            ids = ids + [PAD_IDX] * (max_len - len(ids))
        return ids

    def __len__(self):
        return len(self.token2idx)

    def save(self, path):
        with open(path, "wb") as f:
            pickle.dump({"token2idx": self.token2idx, "min_freq": self.min_freq,
                         "max_size": self.max_size}, f)

    @classmethod
    def load(cls, path):
        with open(path, "rb") as f:
            data = pickle.load(f)
        vocab = cls(min_freq=data["min_freq"], max_size=data["max_size"])
        vocab.token2idx = data["token2idx"]
        vocab.idx2token = {v: k for k, v in vocab.token2idx.items()}
        return vocab


def combine_title_and_text(title, text):
    """Articles are represented as the headline followed by the body."""
    title = title or ""
    text = text or ""
    return f"{title} . {text}"
