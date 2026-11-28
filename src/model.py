"""Deep learning models for fake-news text classification.

BiLSTMAttention is the primary model used by the Streamlit app: a bidirectional
LSTM encoder followed by an additive attention layer, which both improves
accuracy over a plain last-hidden-state BiLSTM and gives per-word attention
weights that can be shown to the user as an explanation.

TextCNN is a lighter convolutional baseline (Kim, 2014 style) used only for
the model-comparison experiment in the report.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F


class BiLSTMAttention(nn.Module):
    def __init__(self, vocab_size, embed_dim=128, hidden_dim=128, num_layers=1,
                 dropout=0.3, pad_idx=0):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=pad_idx)
        self.lstm = nn.LSTM(
            embed_dim, hidden_dim, num_layers=num_layers,
            batch_first=True, bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.attn = nn.Linear(hidden_dim * 2, 1)
        self.dropout = nn.Dropout(dropout)
        self.fc1 = nn.Linear(hidden_dim * 2, 64)
        self.fc2 = nn.Linear(64, 1)

    def forward(self, input_ids, lengths, return_attention=False):
        mask = (input_ids != 0)  # True where a real token is present
        embedded = self.embedding(input_ids)

        packed = nn.utils.rnn.pack_padded_sequence(
            embedded, lengths.cpu(), batch_first=True, enforce_sorted=False
        )
        packed_out, _ = self.lstm(packed)
        outputs, _ = nn.utils.rnn.pad_packed_sequence(
            packed_out, batch_first=True, total_length=input_ids.size(1)
        )  # (batch, seq_len, hidden*2)

        attn_scores = self.attn(outputs).squeeze(-1)  # (batch, seq_len)
        attn_scores = attn_scores.masked_fill(~mask, float("-inf"))
        attn_weights = F.softmax(attn_scores, dim=1)  # (batch, seq_len)

        context = torch.bmm(attn_weights.unsqueeze(1), outputs).squeeze(1)  # (batch, hidden*2)
        x = self.dropout(F.relu(self.fc1(context)))
        logit = self.fc2(x).squeeze(-1)  # (batch,)

        if return_attention:
            return logit, attn_weights
        return logit


class TextCNN(nn.Module):
    def __init__(self, vocab_size, embed_dim=128, num_filters=100,
                 kernel_sizes=(3, 4, 5), dropout=0.3, pad_idx=0):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=pad_idx)
        self.convs = nn.ModuleList([
            nn.Conv1d(embed_dim, num_filters, kernel_size=k) for k in kernel_sizes
        ])
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(num_filters * len(kernel_sizes), 1)

    def forward(self, input_ids, lengths=None, return_attention=False):
        embedded = self.embedding(input_ids).transpose(1, 2)  # (batch, embed_dim, seq_len)
        conv_outs = [F.relu(conv(embedded)) for conv in self.convs]
        pooled = [F.max_pool1d(c, c.size(2)).squeeze(2) for c in conv_outs]
        features = torch.cat(pooled, dim=1)
        features = self.dropout(features)
        logit = self.fc(features).squeeze(-1)
        return logit


def build_model(name, vocab_size, **kwargs):
    name = name.lower()
    if name == "bilstm_attention":
        return BiLSTMAttention(vocab_size, **kwargs)
    if name == "cnn":
        return TextCNN(vocab_size, **kwargs)
    raise ValueError(f"Unknown model name: {name}")
