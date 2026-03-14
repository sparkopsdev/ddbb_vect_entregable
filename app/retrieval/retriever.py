from __future__ import annotations

from app.config import settings
from app.pipeline.embedder import BGEEmbedder
from app.retrieval.reranker import CrossEncoderReranker
from app.schemas import RetrievedChunk
from app.vectorstore.weaviate_store import WeaviateStore


class Retriever:
    def __init__(self) -> None:
        self.embedder = BGEEmbedder(settings.embedding_model)
        self.store = WeaviateStore()
        self.reranker = CrossEncoderReranker(settings.reranker_model)

    def retrieve(self, question: str, top_k: int, filters: dict | None = None) -> tuple[list[RetrievedChunk], list[RetrievedChunk]]:
        query_vector = self.embedder.encode([question])[0]
        initial = self.store.hybrid_search(
            query=question,
            query_vector=query_vector,
            top_k=top_k,
            alpha=settings.alpha,
            filters=filters,
        )
        reranked = self.reranker.rerank(question, initial, top_n=settings.final_k)
        return initial, reranked
