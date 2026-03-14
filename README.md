# RAG dinámico con información actualizada - README y resumen

Repositorio base para un sistema RAG orientado a dominios con información cambiante, como noticias, resultados deportivos, precios, alertas o eventos en tiempo casi real.

## Resumen del stack

Este proyecto combina un pipeline de ingesta incremental con recuperación híbrida y generación asistida por contexto:

- **Embeddings**: `BAAI/bge-m3`, elegido por su buen rendimiento multilingüe y su encaje con recuperación híbrida.
- **Re-ranker**: `BAAI/bge-reranker-v2-m3`, para reordenar candidatos y mejorar la precisión final.
- **Base de datos vectorial**: **Weaviate**, usada para almacenamiento, filtros por metadatos y búsqueda híbrida.
- **LLM**: **Gemini** (configurable; por defecto `gemini-2.5-flash` en `.env.example`), utilizado para sintetizar el contexto recuperado y generar la respuesta final.
- **API**: **FastAPI**, para exponer endpoints de consulta e ingesta.
- **Scheduler**: **APScheduler**, para automatizar refrescos periódicos del corpus.

## Qué hace este proyecto

1. Ingiere datos desde conectores RSS (con un conector de ejemplo implementado).
2. Normaliza, deduplica y trocea documentos.
3. Genera embeddings y realiza upsert en Weaviate.
4. Responde preguntas con búsqueda híbrida, re-ranking y generación con Gemini.
5. Mantiene la base actualizada mediante jobs periódicos y políticas de expiración.

## Estructura

```text
app/
  api/main.py                 # API HTTP
  config.py                   # Configuración vía variables de entorno
  schemas.py                  # Modelos Pydantic
  connectors/
    base.py                   # Interfaz de conectores
    rss_news.py               # Conector de ejemplo para RSS
  pipeline/
    normalizer.py             # Normalización de documentos
    deduper.py                # Detección de duplicados exactos
    chunker.py                # Segmentación de texto
    embedder.py               # Embeddings con BGE-M3
  vectorstore/
    weaviate_store.py         # CRUD y búsqueda en Weaviate
  retrieval/
    retriever.py              # Búsqueda híbrida
    reranker.py               # Re-ranking de candidatos
  llm/
    answer_generator.py       # Construcción de prompt y respuesta final con Gemini
  services/
    ingest_service.py         # Orquestación de ingesta
    query_service.py          # Flujo end-to-end de consulta
  jobs/
    scheduler.py              # Jobs periódicos
scripts/
  init_collection.py          # Crea la colección en Weaviate
  run_ingest.py               # Ejecuta una ingesta manual
  apitester.py                # Test básico de la API
```

## Variables de entorno

Copia `.env.example` a `.env` y completa los valores necesarios.

Variables principales esperadas:

* `WEAVIATE_URL`
* `WEAVIATE_PORT`
* `WEAVIATE_GRPC_PORT`
* `WEAVIATE_API_KEY`
* `WEAVIATE_COLLECTION`
* `GEMINI_API_KEY`
* `GEMINI_MODEL`
* `EMBEDDING_MODEL`
* `RERANKER_MODEL`
* `RSS_FEEDS`
* `RETENTION_HOURS`
* `TOP_K`
* `FINAL_K`
* `ALPHA`

## Arranque local

### 1) Levantar Weaviate

```bash
docker compose up -d
```

### 2) Instalar dependencias

```bash
python -m venv venv
source venv/bin/activate  # En Windows: .\venv\Scripts\activate
pip install -r requirements.txt
```

### 3) Configurar entorno

```bash
cp .env.example .env
```

Edita `.env` y añade, como mínimo, tu clave de Gemini en `GEMINI_API_KEY`. Si no defines `GEMINI_MODEL`, el código usa como valor por defecto `gemini-1.5-flash`.

### 4) Crear la colección

```bash
python -m scripts.init_collection
```

### 5) Ejecutar una ingesta manual

```bash
python scripts/run_ingest.py
```

### 6) Levantar la API

```bash
uvicorn app.api.main:app --reload --host 0.0.0.0 --port 8000
```

### 7) Testear la API

```bash
python -m scripts.apitester
```

### Consulta al sistema

Una vez arrancada la API, puedes enviar preguntas al endpoint correspondiente desde tu cliente HTTP o desde el script de prueba incluido. El flujo de consulta realiza:

1. embedding de la pregunta,
2. búsqueda híbrida en Weaviate,
3. re-ranking de resultados,
4. construcción de contexto,
5. generación de respuesta con Gemini.

### Refresco periódico

El scheduler permite automatizar la ingesta para mantener el índice al día. En el código actual, el job periódico está configurado cada **5 minutos**. Para otros casos de uso, esa frecuencia tendría que ajustarse en `app/jobs/scheduler.py`.

## Observaciones

* Este repositorio es un **esqueleto funcional orientativo**. Necesita credenciales válidas y conectores reales adicionales para un entorno de producción; en el codebase actual el conector implementado es RSS.
* Para preguntas que exigen el dato más reciente en segundos, como marcadores en vivo o precios, conviene combinar este RAG con una llamada directa a la API fuente.
* El LLM no actúa como fuente de verdad: su función es sintetizar únicamente el contexto recuperado.
* El diseño está pensado para crecer hacia una arquitectura más robusta con versionado, trazabilidad y métricas de retrieval.
