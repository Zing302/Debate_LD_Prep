# LD Prep AI — National Circuit Debate Dashboard

An AI-powered Lincoln-Douglas debate preparation platform built for national circuit competitors. Combines a multi-agent LLM system with real OpenCaselist disclosure data to deliver prep-room quality coaching on demand.

## Features

| Panel | What It Does |
|-------|-------------|
| **Opponent Scout** | Pulls live OpenCaselist disclosure, generates round-by-round scouting reports and loss-pattern analysis |
| **Case Builder** | Generates complete ACs and NCs in any style (philosophy, LARP, K, tricks, theory) with real Open Evidence cards |
| **Strategy** | Circuit meta-analysis, round strategy by judge pool, pre-round briefing |
| **Judge Adaptation** | Classifies paradigm (lay/flow/progressive/traditional), adapts case and delivery accordingly |
| **Drill Coach** | CX drills, rebuttal practice, framework challenges, mic input, simulated RFDs with difficulty levels |
| **Topic Analysis** | Deep resolution breakdown — definitions, framework ground, key lit, Aff/Neg win conditions |
| **Block Library** | Generates structured blocks for any argument: analytics, theory answers, framework extensions |
| **Shell Generator** | Theory and kritik shells with all standard components |
| **Philosophy Coach** | Framework explainer modules at VBI/NSD lecture depth |
| **Post-Round Debrief** | Structured coach-quality debrief — what you won, what you lost, what to fix |

## Quick Start

### Backend
```bash
# Install dependencies
pip install -r requirements.txt

# Copy and fill in credentials
cp .env.example .env

# Start the API server (port 8000, hot-reload)
./start-api.sh
```

### Frontend
```bash
cd frontend
npm install
npm run dev   # http://localhost:5173
```

The Vite dev server proxies `/api/*` to `localhost:8000` — no CORS config needed.

### Build data indexes (first time only)
```bash
# Scrape OpenCaselist team/round data
python -m data_pipeline.opencaselist_scraper

# Download Open Evidence camp files
python -m data_pipeline.openev_downloader

# Build search indexes
python -c "
from data_pipeline.evidence_retriever import build_cites_index, build_openev_index
build_cites_index()
build_openev_index()
"
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes | Primary LLM provider (claude-sonnet-4-6) |
| `TABROOM_USERNAME` | For scouting | Tabroom.com login email |
| `TABROOM_PASSWORD` | For scouting | Tabroom.com password |
| `OPENAI_API_KEY` | Optional | Only needed with `--provider openai` |

## Architecture

```
Debate_LD_Prep/
├── api/
│   └── main.py                      # FastAPI backend — all endpoints, SSE streaming
│
├── agents/
│   ├── base_agent.py                # Shared LLM interface (stream_ask / ask)
│   ├── shared_memory.py             # Cross-agent session state
│   ├── orchestrator.py              # CLI intent router
│   ├── strategy_agent.py            # Scouting + OpenCaselist integration
│   ├── case_builder_agent.py        # Case generation with evidence injection
│   ├── judge_adaptation_agent.py    # Paradigm analysis
│   ├── drill_coach_agent.py         # Practice drills
│   ├── topic_analysis_agent.py      # Resolution deep-dive
│   ├── block_agent.py               # Block generation
│   ├── shell_agent.py               # Theory/K shells
│   ├── philosophy_agent.py          # Framework explainers
│   └── debrief_agent.py             # Post-round analysis
│
├── data_pipeline/
│   ├── opencaselist_scraper.py      # OpenCaselist API scraper + team index
│   ├── evidence_retriever.py        # Two-layer evidence search (cites + OpenEv)
│   ├── openev_downloader.py         # Open Evidence DOCX/PDF downloader
│   └── document_parser.py           # DOCX/PDF → structured data
│
├── frontend/src/
│   ├── App.jsx                      # Router
│   ├── components/
│   │   ├── Sidebar.jsx              # Nav + topic setter
│   │   ├── StreamOutput.jsx         # Markdown SSE renderer
│   │   ├── PageHeader.jsx           # Shared panel header
│   │   ├── SegmentedControl.jsx     # Shared Aff/Neg toggle
│   │   ├── ScoutPanel.jsx
│   │   ├── CaseBuilderPanel.jsx
│   │   ├── StrategyPanel.jsx
│   │   ├── JudgePanel.jsx
│   │   ├── DrillPanel.jsx
│   │   ├── TopicAnalysisPanel.jsx
│   │   ├── BlockLibraryPanel.jsx
│   │   ├── ShellGeneratorPanel.jsx
│   │   ├── PhilosophyCoachPanel.jsx
│   │   └── PostRoundDebriefPanel.jsx
│   └── hooks/
│       └── useStream.js             # SSE streaming hook
│
└── tests/                           # 243 tests, all passing
```

## How Streaming Works

All LLM endpoints stream via **Server-Sent Events**. Newlines are encoded as `||n||` so SSE framing isn't broken, then decoded client-side by `useStream.js`. The `StreamOutput` component renders accumulated markdown via `react-markdown` with an animated left-border pulse while streaming.

## Tests

```bash
pytest                    # run all 243 tests
pytest --tb=short         # shorter tracebacks
pytest -k "test_scout"    # run by name pattern
```

## License

Private — for internal use only.
