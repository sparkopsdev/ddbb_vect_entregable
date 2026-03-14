from __future__ import annotations

from app.schemas import NormalizedDocument


class ExactDeduper:
    def dedupe(self, docs: list[NormalizedDocument]) -> list[NormalizedDocument]:
        seen: set[str] = set()
        output: list[NormalizedDocument] = []
        for doc in docs:
            if doc.dedupe_hash in seen:
                continue
            seen.add(doc.dedupe_hash)
            output.append(doc)
        return output
