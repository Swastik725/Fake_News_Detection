"""PyTorch Dataset wrapping the tokenized ISOT fake/real news articles."""
import torch
from torch.utils.data import Dataset

from preprocessing import tokenize, combine_title_and_text, UNK_TOKEN


class NewsDataset(Dataset):
    def __init__(self, dataframe, vocab, max_len=400):
        self.vocab = vocab
        self.max_len = max_len
        self.texts = [
            combine_title_and_text(t, b)
            for t, b in zip(dataframe["title"], dataframe["text"])
        ]
        self.labels = dataframe["label"].astype(int).tolist()

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, idx):
        tokens = tokenize(self.texts[idx])
        if not tokens:
            # A handful of articles become empty after cleaning (e.g. non-English
            # or purely numeric text). Substitute a single <UNK> token so the
            # sequence always has at least one non-padding position; otherwise the
            # attention mask is all-False and softmax produces NaN for that row.
            tokens = [UNK_TOKEN]
        ids = self.vocab.encode(tokens, self.max_len)
        length = min(len(tokens), self.max_len)
        length = max(length, 1)  # avoid zero-length sequences for packed RNNs
        return {
            "input_ids": torch.tensor(ids, dtype=torch.long),
            "length": torch.tensor(length, dtype=torch.long),
            "label": torch.tensor(self.labels[idx], dtype=torch.float32),
        }
