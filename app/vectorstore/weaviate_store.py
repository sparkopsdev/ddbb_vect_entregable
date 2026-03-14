from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

import weaviate
from weaviate.classes.config import Configure, DataType, Property
from weaviate.classes.init import Auth
from weaviate.classes.query import Filter, MetadataQuery
from weaviate.util import generate_uuid5

from app.config import settings
from app.schemas import ChunkRecord, RetrievedChunk


class WeaviateStore:
    def __init__(self) -> None:
        parsed = urlparse(settings.weaviate_url)

        host = parsed.hostname or "localhost"
        http_secure = parsed.scheme == "https"

        connection_kwargs: dict[str, Any] = {
            "http_host": host,
            "http_port": settings.weaviate_port,
            "http_secure": http_secure,
            "grpc_host": host,
            "grpc_port": settings.weaviate_grpc_port,
            "grpc_secure": http_secure,
        }

        if settings.weaviate_api_key:
            connection_kwargs["auth_credentials"] = Auth.api_key(settings.weaviate_api_key)

        self.client = weaviate.connect_to_custom(**connection_kwargs)
        self.collection_name = settings.weaviate_collection

    def close(self) -> None:
        self.client.close()

    def ensure_collection(self) -> None:
        if self.client.collections.exists(self.collection_name):
            return

        self.client.collections.create(
            name=self.collection_name,
            vectorizer_config=Configure.Vectorizer.none(),
            vector_index_config=Configure.VectorIndex.hnsw(),
            properties=[
                Property(name="doc_id", data_type=DataType.TEXT),
                Property(name="chunk_index", data_type=DataType.INT),
                Property(name="text", data_type=DataType.TEXT),
                Property(name="title", data_type=DataType.TEXT),
                Property(name="source", data_type=DataType.TEXT),
                Property(name="source_type", data_type=DataType.TEXT),
                Property(name="language", data_type=DataType.TEXT),
                Property(name="topic", data_type=DataType.TEXT),
                Property(name="published_at", data_type=DataType.DATE),
                Property(name="updated_at", data_type=DataType.DATE),
                Property(name="ingested_at", data_type=DataType.DATE),
                Property(name="dedupe_hash", data_type=DataType.TEXT),
                Property(name="version", data_type=DataType.INT),
                Property(name="is_active", data_type=DataType.BOOL),
                Property(name="expires_at", data_type=DataType.DATE),
                Property(name="canonical_url", data_type=DataType.TEXT),
            ],
        )

    def upsert_chunks(self, chunks: list[ChunkRecord], vectors: list[list[float]]) -> None:
        if not chunks:
            return

        collection = self.client.collections.use(self.collection_name)
        with collection.batch.dynamic() as batch:
            for chunk, vector in zip(chunks, vectors, strict=False):
                object_uuid = generate_uuid5({
                    "doc_id": chunk.doc_id,
                    "chunk_index": chunk.chunk_index,
                })

                batch.add_object(
                    uuid=object_uuid,
                    properties={
                        "doc_id": chunk.doc_id,
                        "chunk_index": chunk.chunk_index,
                        "text": chunk.text,
                        "title": chunk.title,
                        "source": chunk.source,
                        "source_type": chunk.source_type,
                        "language": chunk.language,
                        "topic": chunk.topic,
                        "published_at": _dt(chunk.published_at),
                        "updated_at": _dt(chunk.updated_at),
                        "ingested_at": _dt(chunk.ingested_at),
                        "dedupe_hash": chunk.dedupe_hash,
                        "version": chunk.version,
                        "is_active": chunk.is_active,
                        "expires_at": _dt(chunk.expires_at),
                        "canonical_url": chunk.metadata.get("canonical_url"),
                    },
                    vector=vector,
                )

    def hybrid_search(
        self,
        query: str,
        query_vector: list[float],
        top_k: int = 10,
        alpha: float = 0.65,
        filters: dict[str, Any] | None = None,
    ) -> list[RetrievedChunk]:
        collection = self.client.collections.use(self.collection_name)
        where_filter = self._build_filter(filters)

        response = collection.query.hybrid(
            query=query,
            vector=query_vector,
            alpha=alpha,
            limit=top_k,
            filters=where_filter,
            return_metadata=MetadataQuery(score=True),
        )

        results: list[RetrievedChunk] = []
        for obj in response.objects:
            props = obj.properties
            results.append(
                RetrievedChunk(
                    chunk_id=str(obj.uuid),
                    text=props["text"],
                    title=props["title"],
                    source=props["source"],
                    score=float(getattr(obj.metadata, "score", 0.0) or 0.0),
                    published_at=_parse_dt(props.get("published_at")),
                    metadata={
                        "canonical_url": props.get("canonical_url"),
                        "language": props.get("language"),
                        "topic": props.get("topic"),
                    },
                )
            )
        return results

    def delete_expired(self) -> None:
        collection = self.client.collections.use(self.collection_name)
        collection.data.delete_many(
            where=Filter.by_property("expires_at").less_than(datetime.now(timezone.utc).isoformat())
        )

    def _build_filter(self, filters: dict[str, Any] | None) -> Any | None:
        clauses = [Filter.by_property("is_active").equal(True)]

        if filters:
            for key, value in filters.items():
                if value is None:
                    continue
                clauses.append(Filter.by_property(key).equal(value))

        current = clauses[0]
        for clause in clauses[1:]:
            current = current & clause
        return current


def _dt(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _parse_dt(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception:
        return None