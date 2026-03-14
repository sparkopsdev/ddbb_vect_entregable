from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse

from app.schemas import NormalizedDocument, RawDocument


SPACE_RE = re.compile(r'\s+')


class DocumentNormalizer:
    def normalize(self, raw: RawDocument) -> NormalizedDocument:
        clean_text = self._clean_text(raw.text)
        canonical_url = self._canonicalize_url(str(raw.url)) if raw.url else None
        dedupe_hash = hashlib.sha256(self._dedupe_basis(raw.title, clean_text).encode('utf-8')).hexdigest()
        doc_id = hashlib.sha256(f'{raw.source}|{raw.external_id}'.encode('utf-8')).hexdigest()
        return NormalizedDocument(
            doc_id=doc_id,
            canonical_url=canonical_url,
            title=self._clean_text(raw.title),
            clean_text=clean_text,
            published_at=raw.published_at,
            updated_at=raw.updated_at,
            ingested_at=datetime.now(timezone.utc),
            source=raw.source,
            source_type=raw.source_type,
            language=raw.language,
            topic=raw.topic,
            dedupe_hash=dedupe_hash,
            metadata=raw.metadata,
        )

    @staticmethod
    def _clean_text(text: str) -> str:
        text = text.replace('\u00a0', ' ').strip()
        return SPACE_RE.sub(' ', text)

    @staticmethod
    def _dedupe_basis(title: str, body: str) -> str:
        return f'{title.lower().strip()}|{body[:2000].lower().strip()}'

    @staticmethod
    def _canonicalize_url(url: str) -> str:
        parsed = urlparse(url)
        return urlunparse((parsed.scheme, parsed.netloc, parsed.path, '', '', ''))
