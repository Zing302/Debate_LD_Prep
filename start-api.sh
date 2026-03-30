#!/bin/bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
.venv/bin/uvicorn api.main:app --reload --port 8000
