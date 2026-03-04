# AI Restaurant Recommendation Service — Architecture

## Overview

An AI-powered restaurant recommendation service that takes user preferences (price, place, rating, cuisine), queries a curated dataset, invokes an LLM for reasoning and ranking, and returns clear, actionable restaurant recommendations.

**Data Source:** [Hugging Face — ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation)  
- ~51.7k rows, ~152 MB (Parquet)  
- Columns: `name`, `address`, `location`, `cuisines`, `rate`, `approx_cost(for two people)`, `rest_type`, `online_order`, `book_table`, `votes`, `reviews_list`, `listed_in(type)`, `listed_in(city)`, etc.

---

## User Preferences → Dataset Mapping

| User Preference | Dataset Field(s) | Notes |
|-----------------|-----------------|-------|
| **Price** | `approx_cost(for two people)` | Cost for two people |
| **Place** | `location`, `listed_in(city)`, `address` | Area, city, full address |
| **Rating** | `rate` | Restaurant rating |
| **Cuisine** | `cuisines` | Comma-separated cuisine types |

---

## System Architecture (High-Level)

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Client    │────▶│  API / Backend   │────▶│  Data Layer     │
│  (Web/CLI)  │     │  (FastAPI/Flask) │     │  (HuggingFace)  │
└─────────────┘     └────────┬─────────┘     └─────────────────┘
                            │
                            ▼
                     ┌──────────────────┐
                     │  LLM Service     │
                     │  (Groq)          │
                     └──────────────────┘
```

---

## Phased Implementation Plan

### Phase 1: Foundation & Data Pipeline

**Goal:** Set up the project, load the dataset, and expose a clean data interface.

| Task | Description |
|------|-------------|
| 1.1 Project setup | Python project structure, `requirements.txt`, virtual env, `.env` for secrets |
| 1.2 Dataset integration | Load Zomato dataset via `datasets` library from Hugging Face |
| 1.3 Data preprocessing | Normalize `rate`, `approx_cost`, `cuisines`, `location`; handle nulls and edge cases |
| 1.4 Data access layer | Abstract data loading and filtering (by price, place, rating, cuisine) behind a repository/service |
| 1.5 Local cache (optional) | Persist dataset locally (Parquet/CSV) for faster loads and offline use |

**Deliverables:**  
- Working data pipeline that returns filtered restaurants from the dataset  
- Unit tests for filtering logic  

---

### Phase 2: Core Recommendation Engine

**Goal:** Implement the recommendation logic without LLM.

| Task | Description |
|------|-------------|
| 2.1 Preference model | Define input schema: `price_range`, `place` (city/location), `min_rating`, `cuisines` |
| 2.2 Filtering engine | Apply filters on dataset; support partial matches (e.g., cuisine substring) |
| 2.3 Ranking logic | Score and rank results (rating, votes, price match) |
| 2.4 Top-N selection | Return top N restaurants (configurable) |
| 2.5 Response format | Structured output: name, address, rating, cost, cuisines, highlights |

**Deliverables:**  
- Recommendation engine that returns ranked results from filtered data  
- Integration tests with sample preferences  

---

### Phase 3: LLM Integration

**Goal:** Use Groq LLM to refine and explain recommendations.

| Task | Description |
|------|-------------|
| 3.1 LLM provider setup | Integrate **Groq** API (fast inference, low latency) |
| 3.2 Prompt design | System + user prompts: user preferences + candidate list → LLM reasoning |
| 3.3 LLM orchestration | Send filtered candidates to LLM; ask for top picks + short explanations |
| 3.4 Output parsing | Parse LLM response into structured recommendations (JSON or structured output) |
| 3.5 Fallback behavior | If LLM fails, return raw ranked results from Phase 2 |

**Deliverables:**  
- LLM-enhanced recommendations with explanations  
- Configurable model and temperature  

---

### Phase 4: API & Service Layer

**Goal:** Expose the service via a REST API.

| Task | Description |
|------|-------------|
| 4.1 API framework | FastAPI (or Flask) with OpenAPI docs |
| 4.2 Endpoints | `POST /recommend` — accepts preferences, returns recommendations |
| 4.3 Request validation | Pydantic models for input validation |
| 4.4 Error handling | Graceful handling of invalid input, LLM errors, empty results |
| 4.5 Rate limiting & security | Basic rate limiting, API key (optional) |

**Deliverables:**  
- REST API with `/recommend` endpoint  
- OpenAPI/Swagger documentation  

---

### Phase 5: Client & UX

**Goal:** Provide a usable interface for end users.

| Task | Description |
|------|-------------|
| 5.1 CLI client | Simple CLI to call the API with preference flags |
| 5.2 Web UI (optional) | Minimal web form: price, place, rating, cuisine → display results |
| 5.3 Result presentation | Clear formatting: name, rating, cost, cuisines, short LLM summary |

**Deliverables:**  
- CLI tool for quick testing  
- Optional web UI for demos  

---

### Phase 6: Production Readiness & UI

**Goal:** Harden for deployment, add a web UI page, and establish operations.

| Task | Description |
|------|-------------|
| 6.1 Web UI page | Full-featured web interface: preference form (price, place, rating, cuisine) → display recommendations with LLM explanations |
| 6.2 Logging & monitoring | Structured logs, basic metrics (latency, errors) |
| 6.3 Configuration | External config for model, dataset path, API keys |
| 6.4 Caching | Cache LLM responses for repeated queries (e.g., Redis or in-memory) |
| 6.5 Containerization | Dockerfile for API and optional docker-compose |
| 6.6 CI/CD | GitHub Actions for tests and lint |

**Deliverables:**  
- Web UI page for end users  
- Docker image, basic monitoring, CI pipeline  

---

## Suggested Project Structure

```
myfirst-genAI-project/
├── ARCHITECTURE.md           # This file
├── README.md
├── requirements.txt
├── pyproject.toml
├── .env.example
├── phase1/                   # Phase 1: Foundation & Data Pipeline
│   ├── __init__.py
│   ├── config.py             # Configuration
│   └── data/
│       ├── __init__.py
│       ├── loader.py         # HuggingFace dataset loading
│       ├── preprocessor.py   # Data cleaning & normalization
│       └── repository.py     # Data access / filtering
├── phase2/                   # Phase 2: Core Recommendation Engine
│   └── ...
├── phase3/                   # Phase 3: LLM Integration (Groq)
│   ├── __init__.py
│   ├── config.py             # Groq settings (API key, model, temperature)
│   ├── client.py             # Groq API client wrapper
│   ├── prompts.py            # System + user prompt templates
│   └── llm_recommender.py    # LLMRecommendationEngine (orchestrates Phase 2 + Groq)
├── phase4/                   # Phase 4: API & Service Layer
│   ├── __init__.py
│   ├── models.py             # Pydantic request/response schemas
│   └── app.py                # FastAPI app with /recommend endpoint
├── phase5/                   # Phase 5: Client & UX
│   ├── __init__.py
│   └── cli.py                # CLI client that calls Phase 4 API
├── phase6/                   # Phase 6: Production & UI
│   └── ...
├── cli/
│   └── recommend.py          # CLI client
├── frontend/                 # Web UI (Phase 6)
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── tests/
│   ├── phase1/
│   │   └── test_data_pipeline.py
│   ├── phase2/
│   │   └── test_recommender.py
│   ├── phase3/
│   │   └── test_llm_recommender.py
│   ├── phase4/
│   │   └── test_api.py
│   ├── phase5/
│   │   └── test_cli.py
│   └── ...
└── docker/
    └── Dockerfile
```

---

## Technology Stack (Recommended)

| Layer | Technology |
|-------|------------|
| Language | Python 3.10+ |
| Data | `datasets` (Hugging Face), `pandas` |
| API | FastAPI |
| LLM | Groq API |
| Validation | Pydantic |
| Testing | pytest |
| Container | Docker |

---

## Dependencies & Environment

- **API keys:** Groq API key for LLM
- **Hugging Face:** Dataset is public; no auth required for read
- **Optional:** Redis for response caching in Phase 6

---

## Success Criteria by Phase

| Phase | Success Criteria |
|-------|-------------------|
| 1 | Dataset loads; filters return correct subsets |
| 2 | Engine returns ranked recommendations for valid preferences |
| 3 | LLM adds explanations; output is parseable and useful |
| 4 | API accepts requests and returns JSON recommendations |
| 5 | CLI and/or web UI allow end-to-end testing |
| 6 | Web UI page works; service runs in Docker; tests pass in CI |

---

## Risk & Mitigation

| Risk | Mitigation |
|------|------------|
| LLM latency/cost | Use small/fast model; cache responses; limit candidates sent to LLM |
| Dataset schema changes | Abstract column names in config; version dataset |
| Empty results | Fallback to relaxed filters; clear user messaging |
| Rate limits (LLM API) | Implement retries, backoff; consider local models |

---

*Document version: 1.0 — Architecture only; no implementation started.*
