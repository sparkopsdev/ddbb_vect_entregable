#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import requests


DEFAULT_QUESTION = "¿Qué pasó hoy con el mercado de IA generativa?"


def color(text: str, code: str, enabled: bool) -> str:
    if not enabled:
        return text
    return f"\033[{code}m{text}\033[0m"


def print_title(text: str, enabled: bool) -> None:
    print("\n" + color(f"=== {text} ===", "1;36", enabled))


def print_kv(key: str, value: Any, enabled: bool) -> None:
    print(f"{color(key + ':', '1;33', enabled)} {value}")


def safe_json(response: requests.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return response.text


def request_json(method: str, url: str, *, expected_status: int | None = None, **kwargs: Any) -> tuple[bool, requests.Response, Any]:
    try:
        response = requests.request(method, url, timeout=kwargs.pop("timeout", 120), **kwargs)
        payload = safe_json(response)
        ok = expected_status is None or response.status_code == expected_status
        return ok, response, payload
    except requests.RequestException as exc:
        class DummyResponse:
            status_code = 0
            headers: dict[str, str] = {}
        return False, DummyResponse(), {"error": str(exc)}


def pretty_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, default=str)


def fetch_openapi(base_url: str) -> dict[str, Any] | None:
    ok, response, payload = request_json("GET", f"{base_url}/openapi.json", expected_status=200)
    if ok and isinstance(payload, dict):
        return payload
    print(f"No se pudo leer openapi.json ({response.status_code}).")
    print(pretty_json(payload))
    return None


def test_health(base_url: str, use_color: bool) -> bool:
    print_title("GET /health", use_color)
    ok, response, payload = request_json("GET", f"{base_url}/health", expected_status=200)
    print_kv("Status code", response.status_code, use_color)
    print(pretty_json(payload))
    return ok


def test_ingest(base_url: str, use_color: bool) -> bool:
    print_title("POST /ingest", use_color)
    ok, response, payload = request_json("POST", f"{base_url}/ingest", expected_status=200)
    print_kv("Status code", response.status_code, use_color)
    print(pretty_json(payload))
    return ok


def test_ask(base_url: str, use_color: bool, question: str, top_k: int, filters: dict[str, Any] | None) -> bool:
    print_title("POST /ask", use_color)
    body: dict[str, Any] = {"question": question, "top_k": top_k}
    if filters is not None:
        body["filters"] = filters

    ok, response, payload = request_json("POST", f"{base_url}/ask", expected_status=200, json=body)
    print_kv("Status code", response.status_code, use_color)

    if ok and isinstance(payload, dict):
        answer = payload.get("answer", "")
        citations = payload.get("citations", [])
        debug = payload.get("debug", {})

        print(color("\nRespuesta", "1;32", use_color))
        print(answer or "(vacía)")

        print(color("\nCitas", "1;32", use_color))
        if citations:
            for idx, citation in enumerate(citations, start=1):
                title = citation.get("title") or "Sin título"
                source = citation.get("source") or "Sin fuente"
                url = citation.get("url") or citation.get("canonical_url") or ""
                print(f"[{idx}] {title} | {source}")
                if url:
                    print(f"    {url}")
        else:
            print("(sin citas)")

        print(color("\nDebug", "1;32", use_color))
        print(pretty_json(debug))
    else:
        print(pretty_json(payload))

    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Prueba los endpoints de la API RAG y muestra la respuesta de forma legible.")
    parser.add_argument("--base-url", default="http://localhost:8000", help="URL base de la API")
    parser.add_argument("--question", default=DEFAULT_QUESTION, help="Pregunta para /ask")
    parser.add_argument("--top-k", type=int, default=8, help="top_k para /ask")
    parser.add_argument("--filters", help="JSON con filtros para /ask, por ejemplo '{\"source\":\"xataka\"}'")
    parser.add_argument("--skip-ingest", action="store_true", help="No llamar a /ingest")
    parser.add_argument("--no-color", action="store_true", help="Desactiva colores ANSI")
    args = parser.parse_args()

    use_color = not args.no_color and sys.stdout.isatty()
    base_url = args.base_url.rstrip("/")

    filters = None
    if args.filters:
        try:
            filters = json.loads(args.filters)
        except json.JSONDecodeError as exc:
            print(f"Error parsing --filters: {exc}")
            return 2

    print_title("Descubriendo endpoints", use_color)
    spec = fetch_openapi(base_url)
    if spec:
        paths = spec.get("paths", {})
        for path, methods in paths.items():
            allowed = ", ".join(m.upper() for m in methods.keys())
            print(f"{path}: {allowed}")

    results: list[tuple[str, bool]] = []
    results.append(("GET /health", test_health(base_url, use_color)))

    if not args.skip_ingest:
        results.append(("POST /ingest", test_ingest(base_url, use_color)))

    results.append(("POST /ask", test_ask(base_url, use_color, args.question, args.top_k, filters)))

    print_title("Resumen", use_color)
    overall_ok = True
    for name, ok in results:
        status = color("OK", "1;32", use_color) if ok else color("FAIL", "1;31", use_color)
        print(f"{name}: {status}")
        overall_ok = overall_ok and ok

    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
