"""FastAPI app: /api/chat (RAG Q&A), /api/simulate (paper investing), /healthz, and the single-page UI."""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from .assumptions import (ASSET_ORDER, ASSETS, CORR, DAMODARAN_URL, DATA_PERIOD, DEFAULT_INFLATION, DISCLAIMER,
                          INFLATION_SOURCE)
from .config import Settings
from .embeddings import HashingEmbedder, OpenAIEmbedder
from .explain import explain
from .limits import LRUCache, RateLimiter
from .llm import LLMClient
from .qa import answer_question
from .rag import VectorStore, load_chunks, load_sources
from .simulator import simulate

STATIC = Path(__file__).resolve().parent / "static"
log = logging.getLogger("fin-helper")
logging.basicConfig(level=logging.INFO, format="%(message)s")


class ChatRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class SimRequest(BaseModel):
    initial: float = Field(ge=0, le=10_000_000)
    monthly: float = Field(ge=0, le=1_000_000)
    years: int = Field(ge=1, le=60)
    allocation: dict[str, float]
    inflation: float = Field(default=DEFAULT_INFLATION, ge=0, le=0.2)
    n_paths: int = Field(default=2000, ge=200, le=5000)
    seed: int | None = 42
    explain: bool = True


def build_store(settings: Settings):
    chunks = load_chunks(settings.docs_dir, settings.chunk_words, settings.chunk_overlap)
    if settings.llm_api_key and not settings.use_local_embeddings:
        try:
            return VectorStore(OpenAIEmbedder(settings.llm_api_key, settings.llm_base_url, settings.embed_model), chunks)
        except Exception as exc:  # bad key, network, wrong provider -> degrade, don't crash
            log.warning(json.dumps({"event": "embed_fallback", "error": exc.__class__.__name__}))
    return VectorStore(HashingEmbedder(), chunks)


def create_app(settings: Settings | None = None, llm: LLMClient | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    if llm is None and settings.llm_api_key:
        llm = LLMClient(settings.llm_api_key, settings.llm_base_url, settings.llm_model, settings.llm_token_param)

    app = FastAPI(title="FinLit Helper", docs_url="/docs")
    store = build_store(settings)
    sources = load_sources(settings.docs_dir)
    cache = LRUCache(settings.cache_size)
    chat_limit = RateLimiter(settings.rate_limit_per_min)
    sim_limit = RateLimiter(settings.rate_limit_per_min * 2)
    log.info(json.dumps({"event": "startup", "chunks": len(store.chunks), "embedder": store.embedder.name,
                         "llm": bool(llm)}))

    def client_ip(request: Request) -> str:
        fwd = request.headers.get("x-forwarded-for")
        return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown")

    @app.middleware("http")
    async def access_log(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        log.info(json.dumps({"event": "request", "method": request.method, "path": request.url.path,
                             "status": response.status_code, "ms": round((time.perf_counter() - start) * 1000)}))
        return response

    @app.get("/healthz")
    def healthz():
        return {"status": "ok", "chunks": len(store.chunks), "embedder": store.embedder.name,
                "llm_configured": llm is not None}

    @app.get("/api/assumptions")
    def assumptions():
        return {"assets": [{"key": k, **ASSETS[k]} for k in ASSET_ORDER], "inflation": DEFAULT_INFLATION,
                "inflation_source": INFLATION_SOURCE, "data_period": list(DATA_PERIOD), "data_url": DAMODARAN_URL,
                "correlation": CORR.round(2).tolist(), "disclaimer": DISCLAIMER}

    @app.post("/api/chat")
    def chat(req: ChatRequest, request: Request):
        if not chat_limit.allow(client_ip(request)):
            raise HTTPException(429, "Too many questions, please wait a minute.")
        key = " ".join(req.question.lower().split())
        if (hit := cache.get(key)) is not None:
            return {**hit, "cached": True}
        result = answer_question(req.question, store, llm, settings, sources)
        if result["mode"] == "llm":  # only cache real LLM answers
            cache.put(key, result)
        return result

    @app.post("/api/simulate")
    def simulate_endpoint(req: SimRequest, request: Request):
        if not sim_limit.allow(client_ip(request)):
            raise HTTPException(429, "Too many simulations, please wait a minute.")
        try:
            result = simulate(req.initial, req.monthly, req.years, req.allocation, req.inflation, req.n_paths, req.seed)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        if req.explain:
            result["explanation"], result["explanation_source"] = explain(result, llm)
        return result

    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html")

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        log.error(json.dumps({"event": "error", "path": request.url.path, "type": exc.__class__.__name__}))
        return JSONResponse({"detail": "Something went wrong on our side."}, status_code=500)

    return app


app = create_app()
