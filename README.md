# AI Financial Literacy Helper

An AI personal-finance helper with two parts:

- **Ask**: a RAG chatbot. Your question is matched against a small corpus of finance articles (FAISS vector search), and an LLM writes a short answer that cites its sources. It refuses to give "buy this stock" advice as it isn't a financial advisor.
- **Simulate**: paper investing. Choose a starting amount, a monthly contribution, a number of years and an asset mix. A Monte Carlo simulation (2,000 market paths) shows a typical outcome and a range for weak and strong markets, in nominal and inflation-adjusted dollars.

**the LLM never does the math.** All numbers come from `app/simulator.py`; the LLM only explains them.

## Simulator assumptions

| Asset | Average yearly return | Volatility | Source |
|---|---|---|---|
| Stocks (S&P 500) | 11.9% | 19.4% | Damodaran 1928-2025 |
| Bonds (10-year Treasury) | 4.8% | 7.9% | Damodaran 1928-2025 |
| Cash (3-month T-bills) | 3.4% | 3.0% | Damodaran 1928-2025 |
| Real estate (US home prices) | 4.4% | 6.2% | Damodaran 1928-2025 |
| Gold | 7.4% | 21.5% | Damodaran 1928-2025 |
| Crypto | 12% | 70% | illustrative assumption |

Averages are arithmetic means of annual returns. The S&P 500's compound (geometric) return over the same period is about 10.0%. Correlations come from the same annual series. Inflation is 3%, about the long-run US average. 
Source: [Damodaran, Historical Returns on Stocks, Bonds and Bills (https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/histretSP.html) (January 2026 update).

## Docker

```bash
docker build -t fin-helper:dev .
docker run --rm -p 8080:8080 -e LLM_API_KEY="$LLM_API_KEY" fin-helper:dev
curl localhost:8080/healthz
```

## Deploy to GCP (Terraform)

```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars   # set project_id
gcloud auth login && gcloud auth application-default login
PROJECT_ID=ieor4577 ./scripts/deploy.sh
```

## API

| Endpoint | Purpose |
|---|---|
| `GET /healthz` | health check (chunk count, embedder, whether an LLM is configured) |
| `POST /api/chat` `{question}` | answer + citations + `mode` (`llm`, `extractive`, `refused`, `no_context`) |
| `POST /api/simulate` `{initial, monthly, years, allocation}` | percentiles, yearly series, probabilities, explanation |
| `GET /api/assumptions` | asset-class assumptions shown in the UI |
| `GET /docs` | auto-generated OpenAPI docs |

## What is where

| Path | What it is |
|---|---|
| `app/main.py` | FastAPI app, endpoints, rate limiting, caching, JSON logs |
| `app/rag.py` | chunking, FAISS index, retrieval |
| `app/embeddings.py` | offline hashed TF-IDF embedder and OpenAI embedder |
| `app/qa.py` | guardrail, retrieve, prompt, LLM or extractive answer, citations |
| `app/guardrails.py` | refuses personalised buy/sell requests |
| `app/llm.py` | OpenAI-compatible chat client |
| `app/simulator.py` | future value and Monte Carlo maths |
| `app/assumptions.py` | returns, volatility and correlations computed from `data/market/` at startup |
| `data/market/damodaran_returns_1928_2025.csv` | US annual returns 1928-2025 (Damodaran, NYU Stern) |
| `app/explain.py` | plain-English summary of simulation results |
| `app/limits.py` | rate limiter and LRU cache |
| `app/static/index.html` | the two-tab UI |
| `data/docs/` | corpus (Wikipedia, CC BY-SA) + `sources.json`; see `data/ATTRIBUTION.md` |
| `tests/` | 39 tests (simulator maths, assumptions, RAG, guardrails, API) |
| `terraform/` | registry, secret, service account, Cloud Run or VM |
| `scripts/` | `deploy.sh`, `chunk_experiment.py`, `prepare_corpus.py` |
| `.github/workflows/ci.yml`, `.gitlab-ci.yml` | tests, Docker build, `terraform validate` |

## Known limitations

- The corpus is three Wikipedia articles.
- Simulator assumptions are historical US averages (1928-2025), not forecasts. Each year is drawn independently, so streaks (like the 1970s) and changing interest-rate regimes aren't modelled. Gold was price-fixed before 1971, which flattens its early history. Crypto is an assumption, not data.
- The guardrail is a regex heuristic plus a system prompt, not a complete safety system.
- Rate limit and cache are in memory (per container).
