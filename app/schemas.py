from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl


class RawDocument(BaseModel):
    source: str
    source_type: Literal['rss', 'api', 'webhook', 'manual']
    external_id: str
    url: HttpUrl | None = None
    title: str
    text: str
    published_at: datetime | None = None
    updated_at: datetime | None = None
    language: str = 'es'
    topic: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class NormalizedDocument(BaseModel):
    doc_id: str
    canonical_url: str | None = None
    title: str
    clean_text: str
    published_at: datetime | None = None
    updated_at: datetime | None = None
    ingested_at: datetime
    source: str
    source_type: str
    language: str
    topic: str | None = None
    dedupe_hash: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChunkRecord(BaseModel):
    chunk_id: str
    doc_id: str
    chunk_index: int
    text: str
    title: str
    source: str
    source_type: str
    language: str
    topic: str | None = None
    published_at: datetime | None = None
    updated_at: datetime | None = None
    ingested_at: datetime
    dedupe_hash: str
    version: int = 1
    is_active: bool = True
    expires_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class AskRequest(BaseModel):
    question: str
    top_k: int = 8
    filters: dict[str, Any] | None = None


class RetrievedChunk(BaseModel):
    chunk_id: str
    text: str
    title: str
    source: str
    score: float
    published_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class AskResponse(BaseModel):
    answer: str
    citations: list[dict[str, Any]]
    debug: dict[str, Any] = Field(default_factory=dict)
