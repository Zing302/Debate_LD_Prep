# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Backend (Python / FastAPI)
```bash
# Start the API server (port 8000, hot-reload)
./start-api.sh
# or directly:
.venv/bin/uvicorn api.main:app --reload --port 8000

# CLI interactive chat mode
python main.py
python main.py --provider anthropic --model claude-sonnet-4-6
python main.py --index   # build OpenCaselist indexes first, then start chat

# Build data indexes (run once after scraping)
python -m data_pipeline.opencaselist_scraper   # scrape HSLD team/round data
python -m data_pipeline.openev_downloader      # download Open Evidence files
python -c "from data_pipeline.evidence_retriever import build_cites_index, build_openev_index; build_cites_index(); build_openev_index()"
```

### Frontend (React / Vite)
```bash
cd frontend
npm run dev       # dev server on port 5173 (proxies /api → localhost:8000)
npm run build     # production build → frontend/dist/
npm run lint      # ESLint
```

### Tests
```bash
pytest                              # all tests (136 total, all should pass)
pytest tests/test_schema.py         # single file
pytest tests/test_orchestrator_intents.py -v
pytest -k "test_build_case"         # single test by name
pytest --tb=short                   # shorter tracebacks
```

## Architecture

### Multi-agent system
All agents inherit from `BaseAgent` (`agents/base_agent.py`), which provides:
- `ask(question, context)` — synchronous LLM call
- `stream_ask(question, context)` — generator yielding text chunks (used by FastAPI SSE)
- `_stream_chat()` / `_chat()` — Anthropic and OpenAI backend implementations
- `_load_circuit_knowledge()` — injects `data/circuit_knowledge.md` sections 1+4 into system prompt, but **only for the "Case Builder" agent** to avoid token budget issues

The `Orchestrator` (`agents/orchestrator.py`) is the primary entry point for both the CLI and the API's drill endpoint. It uses keyword-based `_classify_intent()` to route requests to one of five specialist agents. **Intent order matters** — more specific checks must come before broader ones (e.g., `adapt_case` before `judge_paradigm`, `meta_analysis` before `topic_analysis`).

`SessionMemory` (`agents/shared_memory.py`) holds all cross-agent state: current topic, opponent notes, judge paradigm, evidence lists, built cases, and conversation history. The FastAPI backend shares a single `_memory` instance for the process lifetime.

### FastAPI backend (`api/main.py`)
- All LLM endpoints stream via **Server-Sent Events** using `StreamingResponse`
- `make_streaming_response(chunk_gen_fn)` wraps any chunk generator; newlines are encoded as `||n||` so SSE framing isn't broken
- Agents are lazily instantiated (global singletons) using `get_*_agent()` helpers
- Default model: `claude-sonnet-4-6` via Anthropic provider

### Frontend (`frontend/src/`)
- `App.jsx` is the router; `Sidebar.jsx` handles navigation and sets the resolution via `POST /api/topic`
- All streaming panels (`ScoutPanel`, `CaseBuilderPanel`, `StrategyPanel`, `JudgePanel`, `DrillPanel`) use `streamPost` from `hooks/useStream.js`, which reads the SSE stream and decodes `||n||` back to `\n`
- `StreamOutput.jsx` renders accumulated markdown via `react-markdown`
- `DrillPanel.jsx` supports mic input via `SpeechRecognition` API and plays coach responses via browser `speechSynthesis`
- Vite proxies `/api/*` to `http://localhost:8000` — no CORS issues in dev

### Data pipeline
Evidence retrieval is two-layered:
1. **OpenCaselist cites** (`data/raw/cites_index.json`) — scraped from `hsld25` caselist
2. **Open Evidence cards** (`data/raw/openev_cards_index.json`) — parsed from downloaded DOCX/PDFs

`search_all_evidence(query, top_n)` in `evidence_retriever.py` merges both sources, deduplicates by tag, and ranks by keyword overlap. Results are injected into case-building prompts (capped at 5 cards, body truncated to 200 chars) to stay within Anthropic's token limits.

`strategy_agent._fetch_opponent_data()` uses fuzzy name matching via `difflib` against `data/raw/team_index.json` as the fast path, with a live OpenCaselist API call as fallback.

### Token budget constraints
- Max tokens per LLM response: **8096** (set in `_stream_chat`)
- Evidence injection: max 5 cards, 200-char body, 300-char cite truncation
- Circuit knowledge: only sections 1+4 of `circuit_knowledge.md`, capped at 1500 words, injected into Case Builder only
- Scout endpoint truncates disclosure data to 30 rounds + 15 cites before sending to LLM

## Environment variables
Copy `.env.example` to `.env`. Required keys:
- `ANTHROPIC_API_KEY` — primary LLM provider
- `TABROOM_USERNAME` / `TABROOM_PASSWORD` — for OpenCaselist scraping
- `OPENAI_API_KEY` — only needed if using `--provider openai`
