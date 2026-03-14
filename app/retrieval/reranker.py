from __future__ import annotations

from FlagEmbedding import FlagReranker

from app.schemas import RetrievedChunk


class CrossEncoderReranker:
    def __init__(self, model_name: str) -> None:
        self.reranker = FlagReranker(model_name, use_fp16=True)

    def rerank(self, query: str, chunks: list[RetrievedChunk], top_n: int = 5) -> list[RetrievedChunk]:
        if not chunks:
            return []
        pairs = [[query, chunk.text] for chunk in chunks]
        scores = self.reranker.compute_score(pairs)
        rescored = []
        for chunk, score in zip(chunks, scores, strict=False):
            chunk.score = float(score)
            rescored.append(chunk)
        rescored.sort(key=lambda c: c.score, reverse=True)
        return rescored[:top_n]
