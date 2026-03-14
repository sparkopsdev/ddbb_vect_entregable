from __future__ import annotations

import google.generativeai as genai

from app.config import settings
from app.schemas import RetrievedChunk


SYSTEM_PROMPT = """
Eres un asistente RAG para información dinámica.
Responde solo con base en el contexto recuperado.
Si el contexto no es suficiente, dilo explícitamente.
Incluye una sección final breve llamada "Fuentes" con referencias [1], [2], etc.
Prioriza la información más reciente cuando haya conflicto entre fragmentos.
""".strip()


class AnswerGenerator:
    def __init__(self) -> None:
        genai.configure(api_key=settings.gemini_api_key)
        self.model = genai.GenerativeModel(settings.gemini_model)

    def generate(self, question: str, chunks: list[RetrievedChunk]) -> str:
        context = self._build_context(chunks)

        prompt = f"""
{SYSTEM_PROMPT}

Pregunta del usuario:
{question}

Contexto recuperado:
{context}

Instrucciones:
- Resume y responde en español.
- No inventes datos que no aparezcan en el contexto.
- Si hay varias fuentes, sintetiza y menciona discrepancias.
- Cita como [1], [2], etc. usando los índices del contexto.
""".strip()

        response = self.model.generate_content(prompt)

        return response.text

    @staticmethod
    def _build_context(chunks: list[RetrievedChunk]) -> str:
        blocks = []
        for idx, chunk in enumerate(chunks, start=1):
            url = chunk.metadata.get('canonical_url')
            blocks.append(
                f"[{idx}] Título: {chunk.title}\n"
                f"Fuente: {chunk.source}\n"
                f"Fecha: {chunk.published_at}\n"
                f"URL: {url}\n"
                f"Texto: {chunk.text}"
            )
        return "\n\n".join(blocks)