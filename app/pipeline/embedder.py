from __future__ import annotations

from typing import Sequence

from FlagEmbedding import BGEM3FlagModel


class BGEEmbedder:
    def __init__(self, model_name: str) -> None:
        self.model = BGEM3FlagModel(model_name, use_fp16=True)

    def encode(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        result = self.model.encode(list(texts), batch_size=8, max_length=8192)
        return result['dense_vecs'].tolist()
