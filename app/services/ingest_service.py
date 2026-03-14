from __future__ import annotations

from app.config import settings
from app.connectors.rss_news import RSSNewsConnector
from app.pipeline.chunker import TextChunker
from app.pipeline.deduper import ExactDeduper
from app.pipeline.embedder import BGEEmbedder
from app.pipeline.normalizer import DocumentNormalizer
from app.vectorstore.weaviate_store import WeaviateStore


class IngestService:
    def __init__(self) -> None:
        self.connector = RSSNewsConnector(settings.rss_feed_list)
        self.normalizer = DocumentNormalizer()
        self.deduper = ExactDeduper()
        self.chunker = TextChunker(retention_hours=settings.retention_hours)
        self.embedder = BGEEmbedder(settings.embedding_model)
        self.store = WeaviateStore()

    def run(self) -> dict:
        raw_docs = self.connector.fetch()
        normalized = [self.normalizer.normalize(doc) for doc in raw_docs]
        unique_docs = self.deduper.dedupe(normalized)

        chunks = []
        for doc in unique_docs:
            chunks.extend(self.chunker.chunk(doc))

        vectors = self.embedder.encode([chunk.text for chunk in chunks]) if chunks else []
        self.store.upsert_chunks(chunks, vectors)
        self.store.delete_expired()
        return {
            'raw_docs': len(raw_docs),
            'normalized_docs': len(normalized),
            'unique_docs': len(unique_docs),
            'chunks': len(chunks),
        }
