from __future__ import annotations

from fastapi import FastAPI

from app.schemas import AskRequest, AskResponse
from app.services.ingest_service import IngestService
from app.services.query_service import QueryService
from app.vectorstore.weaviate_store import WeaviateStore

app = FastAPI(title='RAG dinámico', version='0.1.0')

store = WeaviateStore()
store.ensure_collection()
query_service = QueryService()
ingest_service = IngestService()


@app.get('/health')
def health() -> dict:
    return {'status': 'ok'}


@app.post('/ingest')
def ingest() -> dict:
    return ingest_service.run()


@app.post('/ask', response_model=AskResponse)
def ask(payload: AskRequest) -> AskResponse:
    return query_service.ask(payload.question, top_k=payload.top_k, filters=payload.filters)
