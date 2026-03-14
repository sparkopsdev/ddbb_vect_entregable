# Diseño de un Sistema RAG con Información Actualizada

Este documento describe el diseño de un sistema RAG (Retrieval-Augmented Generation) orientado a trabajar con información actualizada y cambiante en el tiempo. La propuesta cubre la selección del modelo de embeddings, la base de datos vectorial, la estrategia de actualización, la integración con el modelo de lenguaje y la arquitectura general del sistema, junto con una descripción del código desarrollado para implementarlo.

## Stack elegido

- Embeddings: **BAAI/bge-m3**
- Re-ranker: **BAAI/bge-reranker-v2-m3**
- Base de datos vectorial: **Weaviate**
- LLM: **Gemini**
- API: **FastAPI**
- Scheduler: **APScheduler**

## 1. Modelo de embedding

Seleccionaría el modelo de embeddings BGE-M3. Lo considero una opción especialmente adecuada para un sistema RAG con información actualizada porque combina tres ventajas clave: capacidad multilingüe, soporte para textos largos y compatibilidad con recuperación híbrida. En dominios dinámicos, muchas consultas dependen tanto de la similitud semántica como de coincidencias léxicas exactas; por ejemplo, nombres de empresas, siglas bursátiles, resultados de partidos o entidades recién aparecidas. Por ello, BGE-M3 ofrece un equilibrio muy bueno entre cobertura semántica y precisión léxica.

No realizaría fine-tuning en una primera versión. Primero pondría el sistema en producción con el modelo base y recogería datos reales: consultas de usuarios, documentos clicados, consultas sin respuesta, pares consulta-documento relevantes y negativos duros. En una segunda fase sí plantearía un fine-tuning con tripletas (query, positivo, negativo) para mejorar la recuperación en consultas temporales, abreviaturas, entidades ambiguas y terminología específica del dominio.

## 2. Base de datos vectorial

Elegiría Weaviate como base de datos vectorial. La principal razón es que un sistema RAG con información cambiante necesita algo más que búsqueda semántica pura: necesita filtros por fecha, tipo de fuente, idioma, tema o estado del documento, y también una forma sencilla de insertar, actualizar y eliminar registros. Weaviate ofrece estas capacidades de forma nativa y, además, incorpora búsqueda híbrida, lo que resulta especialmente útil en consultas donde importa tanto el significado como la coincidencia exacta de términos recientes.

Frente a FAISS o Chroma, que funcionan muy bien para prototipos o entornos más acotados, Weaviate me parece más adecuado para una arquitectura de producción con datos vivos, porque facilita el mantenimiento operativo y la evolución del sistema.

### Índice

En la implementación desarrollada se utiliza directamente un índice **HNSW** al crear la colección en Weaviate. Esta elección encaja bien con un prototipo operativo que quiere mantener buen rendimiento de búsqueda desde el principio sin introducir complejidad adicional de migración de índice.

### Organización de datos

Organizaría la información en una colección principal llamada ContentChunk. Cada registro representaría un fragmento de documento y tendría, además del vector, metadatos suficientes para filtrar y mantener el sistema:
- `chunk_id`
- `doc_id`
- `title`
- `text`
- `source`
- `source_type`
- `language`
- `topic`
- `published_at`
- `updated_at`
- `ingested_at`
- `dedupe_hash`
- `version`
- `is_active`
- `expires_at`
- `canonical_url`

No separaría inicialmente la información por muchas colecciones distintas, porque eso complica la recuperación global y fragmenta el recall. Preferiría una sola colección con filtros por metadatos. Solo usaría multi-tenancy o separación por colecciones si hubiera varios clientes o dominios totalmente independientes.

Cada chunk tendría un identificador determinista para permitir upsert limpio. Además, conservaría el documento bruto original en un almacén complementario no vectorial, de modo que la base vectorial se dedique a la recuperación y no a ser el sistema de registro primario.

## 3. Estrategia de actualización

### Adquisición de datos

La actualización se articula como una tubería continua de cinco etapas: adquisición, normalización, deduplicación, embeddings e indexación.

En el código actual se implementa un conector específico de **RSS** como ejemplo funcional. El esquema de datos admite otros tipos de fuente (`api`, `webhook`, `manual`), pero esos conectores no están desarrollados todavía en esta base de código.

### Frecuencia

En la implementación actual, el scheduler ejecuta la ingesta cada **5 minutos**, una cadencia razonable para el caso de noticias cubierto por el conector RSS. Para dominios que exijan menor latencia, sería recomendable complementar el sistema con consultas directas a la fuente y parametrizar esa frecuencia.

Los embeddings de la nueva información se generarían en micro-lotes. Solo recalcularía embeddings cuando el contenido realmente cambie. Si una noticia o evento mantiene el mismo texto normalizado y el mismo hash, reutilizaría el vector anterior.

### Flujo de actualización

1. Ingesta.
2. Normalización.
3. Dedupe por hash y URL canónica.
4. Chunking.
5. Embeddings en micro-lotes.
6. Upsert en Weaviate.
7. Marcado o borrado de contenido expirado.

### Evitar duplicados y obsolescencia

- `canonical_url`
- `dedupe_hash`
- `version`
- `expires_at`
- `is_active`
- borrado por filtros o actualización por `doc_id`

## 4. Integración con el LLM

La implementación utiliza **Gemini** a través de `google.generativeai`, con el modelo resuelto por configuración (`GEMINI_MODEL`). En `.env.example` se propone `gemini-2.5-flash`. En esta arquitectura RAG, el LLM no actúa como fuente de verdad, sino como generador que sintetiza el contexto recuperado desde la base vectorial.

### Flujo completo

1. El usuario hace una pregunta.
2. Se recibe la pregunta del usuario y, opcionalmente, filtros de metadatos.
3. Se embebe la consulta.
4. Se ejecuta búsqueda híbrida en Weaviate.
5. Se aplica re-ranking.
6. Se compacta el contexto final.
7. El LLM genera la respuesta con fuentes.

### Mejora de contexto

- búsqueda híbrida,
- filtros por metadatos,
- re-ranking,
- diversidad de fuentes,
- re-ranking de candidatos con `BAAI/bge-reranker-v2-m3`,
- filtrado por metadatos en Weaviate (cuando se proporciona),
- construcción de contexto concatenando los fragmentos finales para el prompt.

## 5. Arquitectura

```mermaid
flowchart TD
    A[Fuentes: RSS] --> B[Ingesta]
    B --> C[Normalización y limpieza]
    C --> D[Deduplicación]
    D --> E[Chunking]
    E --> F[Embeddings BGE-M3]
    F --> G[Weaviate]
    G --> H[Recuperación híbrida]
    H --> I[Re-ranking]
    I --> J[Construcción de contexto]
    J --> K[Gemini configurable]
    K --> L[Respuesta final con fuentes]
    M[Scheduler] --> B
```
> Si no tienes el plugin de Mermaid activo en tu visualizador de Markdown, la imagen está en `./app/pipeline/Diagrama.png`

## Código desarrollado:

El repositorio base incluye:
- conectores,
- pipeline de ingesta,
- cliente de Weaviate,
- retriever híbrido,
- reranker,
- generador de respuesta con Gemini,
- API con FastAPI,
- scheduler de refresco.

## Conclusión

La solución propuesta combina embeddings multilingües, búsqueda híbrida, re-ranking y un LLM desacoplado para construir un sistema RAG capaz de responder sobre información cambiante. En el estado actual del codebase, la base funcional está orientada a ingestar RSS, deduplicar, indexar en Weaviate y responder consultas con re-ranking y generación condicionada por contexto. Esta arquitectura permite construir un prototipo funcional y, al mismo tiempo, deja preparada una base sólida para una evolución posterior hacia un entorno más cercano a producción.
