from __future__ import annotations

from app.llm.answer_generator import AnswerGenerator
from app.retrieval.retriever import Retriever
from app.schemas import AskResponse


class QueryService:
    def __init__(self) -> None:
        self.retriever = Retriever()
        self.answer_generator = AnswerGenerator()

    def ask(self, question: str, top_k: int = 8, filters: dict | None = None) -> AskResponse:
        initial, final_chunks = self.retriever.retrieve(question, top_k=top_k, filters=filters)
        answer = self.answer_generator.generate(question, final_chunks)
        citations = [
            {
                'title': chunk.title,
                'source': chunk.source,
                'url': chunk.metadata.get('canonical_url'),
                'published_at': chunk.published_at.isoformat() if chunk.published_at else None,
            }
            for chunk in final_chunks
        ]
        return AskResponse(
            answer=answer,
            citations=citations,
            debug={
                'retrieved': len(initial),
                'reranked': len(final_chunks),
            },
        )
