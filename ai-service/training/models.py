"""
Three sequential recommendation models for next-item prediction.

All models:
  - Input : padded product-id sequence of length SEQ_LENGTH
  - Output: logits over all product ids (next-item prediction)

Architecture summary:
  RNNModel    — 2-layer vanilla Elman RNN
  LSTMModel   — 2-layer LSTM with dropout
  BiLSTMModel — 2-layer Bidirectional LSTM (concat forward+backward)
"""
import torch
import torch.nn as nn


class RNNModel(nn.Module):
    """Baseline sequential model using simple Elman RNN."""

    def __init__(
        self,
        num_items: int,
        embedding_dim: int = 64,
        hidden_dim: int = 128,
        dropout: float = 0.3,
        num_layers: int = 2,
    ):
        super().__init__()
        self.embedding = nn.Embedding(num_items + 1, embedding_dim, padding_idx=0)
        self.rnn = nn.RNN(
            embedding_dim, hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.dropout = nn.Dropout(dropout)
        self.fc      = nn.Linear(hidden_dim, num_items + 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        emb = self.dropout(self.embedding(x))
        out, _ = self.rnn(emb)
        return self.fc(self.dropout(out[:, -1, :]))


class LSTMModel(nn.Module):
    """Vanilla LSTM — captures long-term user preference patterns."""

    def __init__(
        self,
        num_items: int,
        embedding_dim: int = 64,
        hidden_dim: int = 128,
        dropout: float = 0.3,
        num_layers: int = 2,
    ):
        super().__init__()
        self.embedding = nn.Embedding(num_items + 1, embedding_dim, padding_idx=0)
        self.lstm = nn.LSTM(
            embedding_dim, hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.dropout = nn.Dropout(dropout)
        self.fc      = nn.Linear(hidden_dim, num_items + 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        emb = self.dropout(self.embedding(x))
        out, _ = self.lstm(emb)
        return self.fc(self.dropout(out[:, -1, :]))


class BiLSTMModel(nn.Module):
    """
    Bidirectional LSTM — processes sequence forward and backward.
    Final representation = concat(h_forward, h_backward) → 2 * hidden_dim.
    """

    def __init__(
        self,
        num_items: int,
        embedding_dim: int = 64,
        hidden_dim: int = 128,
        dropout: float = 0.3,
        num_layers: int = 2,
    ):
        super().__init__()
        self.embedding = nn.Embedding(num_items + 1, embedding_dim, padding_idx=0)
        self.bilstm = nn.LSTM(
            embedding_dim, hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.dropout = nn.Dropout(dropout)
        self.fc      = nn.Linear(hidden_dim * 2, num_items + 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        emb = self.dropout(self.embedding(x))
        out, _ = self.bilstm(emb)
        return self.fc(self.dropout(out[:, -1, :]))


MODEL_REGISTRY: dict[str, type] = {
    "RNN":    RNNModel,
    "LSTM":   LSTMModel,
    "BiLSTM": BiLSTMModel,
}
