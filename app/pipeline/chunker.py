from __future__ import annotations

import hashlib
from datetime import timedelta

from app.schemas import ChunkRecord, NormalizedDocument


class TextChunker:
    def __init__(self, chunk_size: int = 900, overlap: int = 120, retention_hours: int = 168) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.retention_hours = retention_hours

    def chunk(self, doc: NormalizedDocument) -> list[ChunkRecord]:
        words = doc.clean_text.split()
        chunks: list[ChunkRecord] = []
        start = 0
        index = 0
        while start < len(words):
            end = min(start + self.chunk_size, len(words))
            text = ' '.join(words[start:end]).strip()
            if text:
                chunk_id = hashlib.sha256(f'{doc.doc_id}|{index}|{doc.dedupe_hash}'.encode('utf-8')).hexdigest()
                expires_at = (doc.ingested_at + timedelta(hours=self.retention_hours)) if self.retention_hours else None
                chunks.append(
                    ChunkRecord(
                        chunk_id=chunk_id,
                        doc_id=doc.doc_id,
                        chunk_index=index,
                        text=text,
                        title=doc.title,
                        source=doc.source,
                        source_type=doc.source_type,
                        language=doc.language,
                        topic=doc.topic,
                        published_at=doc.published_at,
                        updated_at=doc.updated_at,
                        ingested_at=doc.ingested_at,
                        dedupe_hash=doc.dedupe_hash,
                        expires_at=expires_at,
                        metadata={
                            **doc.metadata,
                            'canonical_url': doc.canonical_url,
                        },
                    )
                )
            if end == len(words):
                break
            start = max(0, end - self.overlap)
            index += 1
        return chunks
