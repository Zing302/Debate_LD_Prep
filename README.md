# 🏆 LD Debate AI — Tournament Prep System

An AI-powered Lincoln-Douglas debate preparation platform that beats traditional prep groups by combining **fine-tuned LLMs** with a **multi-agent system** trained on real national circuit data.

## What Is This?

A complete AI debate coaching system that:
- **Analyzes topics** at the level of NSD/SNFI camp lectures
- **Generates competition-ready cases** in all styles (phil, LARP, K, tricks, theory)
- **Scouts opponents** by reading their OpenCaselist disclosure
- **Adapts to judges** by analyzing Tabroom paradigms (lay, flow, progressive, traditional)
- **Runs practice drills** — CX, rebuttals, framework challenges, and simulated RFDs

## Quick Start

### 1. Setup
```bash
# Clone and install
cd Debate_LD_Prep
pip install -r requirements.txt

# Configure credentials
cp .env.example .env
# Edit .env with your API keys
```

### 2. Run the AI Coach
```bash
python main.py

# Or use Anthropic:
python main.py --provider anthropic --model claude-3-5-sonnet-20241022
```

### 3. Example Commands
```
You: set topic "Resolved: A just government ought to prioritize environmental protection over economic growth."

You: analyze topic

You: build me an aff case, philosophy style, for a flow judge

You: scout John Smith from Valley

You: my judge paradigm is: "I'm a parent judge, first time judging debate, please go slow"

You: practice CX — I'm aff

You: what's the best neg strategy for a progressive judge?
```

## Architecture

```
Debate_LD_Prep/
├── main.py                          # CLI entry point
├── requirements.txt                 # Dependencies
├── .env.example                     # Credential template
│
├── agents/                          # Multi-agent system
│   ├── orchestrator.py              # Routes requests to specialist agents
│   ├── base_agent.py                # Shared LLM interface
│   ├── shared_memory.py             # Cross-agent session state
│   ├── topic_monitor_agent.py       # Topic analysis & evidence curation
│   ├── case_builder_agent.py        # Case generation & blocks
│   ├── strategy_agent.py            # Opponent scouting & meta-analysis
│   ├── judge_adaptation_agent.py    # Paradigm analysis & adaptation
│   └── drill_coach_agent.py         # Practice drills & coaching
│
├── data_pipeline/                   # Data collection
│   ├── schema.py                    # Pydantic data models
│   ├── opencaselist_scraper.py      # OpenCaselist API scraper
│   ├── openev_downloader.py         # Open Evidence camp file downloader
│   └── document_parser.py           # DOCX/PDF → structured debate data
│
├── training_data/                   # Fine-tuning data prep
│   └── instruction_generator.py     # Generates instruction-tuning pairs
│
└── fine_tuning/                     # Model training
    └── train.py                     # LoRA/QLoRA fine-tuning script
```

## Multi-Agent System

| Agent | What It Does |
|-------|-------------|
| 🔍 **Topic Monitor** | Analyzes resolutions, identifies key strategies, curates evidence |
| 📝 **Case Builder** | Generates complete cases (AC/NC) in any style with evidence |
| 🕵️ **Strategy** | Scouts opponents via OpenCaselist, analyzes the circuit meta |
| ⚖️ **Judge Adaptation** | Classifies judges and adapts your case/presentation |
| 🥊 **Drill Coach** | Runs CX drills, rebuttal practice, speech eval, simulated RFDs |

## Data Pipeline

### OpenCaselist Scraper
```bash
python -m data_pipeline.opencaselist_scraper
```
Scrapes all HSLD cases, rounds, and citations from the OpenCaselist API.

### Open Evidence Downloader
```bash
python -m data_pipeline.openev_downloader
```
Downloads camp-produced evidence files (NSD, SNFI, Harvard, etc.).

### Document Parser
```bash
python -m data_pipeline.document_parser ./data/raw
```
Converts DOCX/PDF files into structured debate data.

## Fine-Tuning

### Generate Training Data
```bash
python -m training_data.instruction_generator
```

### Train the Model
```bash
python -m fine_tuning.train \
    --base-model meta-llama/Meta-Llama-3.1-8B-Instruct \
    --data ./data/training/instruction_pairs.jsonl \
    --epochs 5 \
    --lora-r 64
```

Requires a GPU with ≥24GB VRAM. Use `--no-4bit` to disable quantization (requires more VRAM).

## Configuration

Copy `.env.example` to `.env` and fill in:

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | Yes* | OpenAI API key for GPT-4o |
| `ANTHROPIC_API_KEY` | Alt* | Anthropic API key for Claude |
| `TABROOM_USERNAME` | For scouting | Tabroom.com login email |
| `TABROOM_PASSWORD` | For scouting | Tabroom.com password |
| `WANDB_API_KEY` | For training | Weights & Biases tracking |

*One of OpenAI or Anthropic is required.

## License

Private — for internal use only.
