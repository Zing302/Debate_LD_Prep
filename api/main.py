"""
FastAPI backend for the LD Debate AI prep dashboard.

All LLM endpoints stream responses using Server-Sent Events (SSE).
A single shared SessionMemory instance is used across all requests
within the lifetime of the process.
"""

from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agents.shared_memory import SessionMemory
from agents.strategy_agent import StrategyAgent
from agents.case_builder_agent import CaseBuilderAgent
from agents.judge_adaptation_agent import JudgeAdaptationAgent
from agents.drill_coach_agent import DrillCoachAgent
from agents.topic_analysis_agent import TopicAnalysisAgent
from agents.block_agent import BlockAgent
from agents.shell_agent import ShellAgent
from agents.philosophy_agent import PhilosophyAgent
from agents.debrief_agent import DebriefAgent
from data_pipeline.schema import Side, DebateStyle, JudgeType, Topic

# ─── App Setup ────────────────────────────────────────────────────────────────

app = FastAPI(title="LD Debate AI API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Shared State ─────────────────────────────────────────────────────────────

# Single session memory shared across all requests
_memory = SessionMemory()

# Agent kwargs — use claude-sonnet-4-6 with anthropic provider
_AGENT_KWARGS = {
    "provider": "anthropic",
    "model": "claude-sonnet-4-6",
}

# Lazily-instantiated agents (avoid importing heavy deps at module load)
_strategy_agent: Optional[StrategyAgent] = None
_case_builder_agent: Optional[CaseBuilderAgent] = None
_judge_agent: Optional[JudgeAdaptationAgent] = None
_drill_agent: Optional[DrillCoachAgent] = None


def get_strategy_agent() -> StrategyAgent:
    global _strategy_agent
    if _strategy_agent is None:
        _strategy_agent = StrategyAgent(**_AGENT_KWARGS)
    return _strategy_agent


def get_case_builder_agent() -> CaseBuilderAgent:
    global _case_builder_agent
    if _case_builder_agent is None:
        _case_builder_agent = CaseBuilderAgent(**_AGENT_KWARGS)
    return _case_builder_agent


def get_judge_agent() -> JudgeAdaptationAgent:
    global _judge_agent
    if _judge_agent is None:
        _judge_agent = JudgeAdaptationAgent(**_AGENT_KWARGS)
    return _judge_agent


def get_drill_agent() -> DrillCoachAgent:
    global _drill_agent
    if _drill_agent is None:
        _drill_agent = DrillCoachAgent(**_AGENT_KWARGS)
    return _drill_agent


_topic_analysis_agent: Optional[TopicAnalysisAgent] = None
_block_agent: Optional[BlockAgent] = None
_shell_agent: Optional[ShellAgent] = None
_philosophy_agent: Optional[PhilosophyAgent] = None
_debrief_agent: Optional[DebriefAgent] = None


def get_topic_analysis_agent() -> TopicAnalysisAgent:
    global _topic_analysis_agent
    if _topic_analysis_agent is None:
        _topic_analysis_agent = TopicAnalysisAgent(**_AGENT_KWARGS)
    return _topic_analysis_agent


def get_block_agent() -> BlockAgent:
    global _block_agent
    if _block_agent is None:
        _block_agent = BlockAgent(**_AGENT_KWARGS)
    return _block_agent


def get_shell_agent() -> ShellAgent:
    global _shell_agent
    if _shell_agent is None:
        _shell_agent = ShellAgent(**_AGENT_KWARGS)
    return _shell_agent


def get_philosophy_agent() -> PhilosophyAgent:
    global _philosophy_agent
    if _philosophy_agent is None:
        _philosophy_agent = PhilosophyAgent(**_AGENT_KWARGS)
    return _philosophy_agent


def get_debrief_agent() -> DebriefAgent:
    global _debrief_agent
    if _debrief_agent is None:
        _debrief_agent = DebriefAgent(**_AGENT_KWARGS)
    return _debrief_agent


# ─── Streaming Helper ─────────────────────────────────────────────────────────

def make_streaming_response(chunk_gen_fn) -> StreamingResponse:
    """
    Call chunk_gen_fn() which returns a generator of text chunks,
    and forward each chunk as an SSE event.
    """
    def generate():
        try:
            for chunk in chunk_gen_fn():
                if chunk:
                    # Escape newlines so SSE framing is preserved
                    safe = chunk.replace("\n", "||n||")
                    yield f"data: {safe}\n\n"
        except Exception as exc:
            yield f"data: ERROR: {exc}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"},
    )


# ─── Request / Response Models ────────────────────────────────────────────────

class TopicRequest(BaseModel):
    resolution: str


class ScoutRequest(BaseModel):
    name: str
    school: str = ""


class BuildCaseRequest(BaseModel):
    side: str          # "Aff" or "Neg"
    style: str         # e.g. "philosophy", "larp", "tricks", "kritik", "theory", "traditional"
    judge_type: Optional[str] = None  # e.g. "lay", "flow", "progressive", "traditional", "flay"


class StrategyRequest(BaseModel):
    side: str


class JudgeRequest(BaseModel):
    paradigm_text: str


class DrillStartRequest(BaseModel):
    type: str   # "cx" or "rebuttal"
    side: str   # "Aff" or "Neg"
    difficulty: str = "standard"  # "easy", "standard", or "aggressive"


class DrillRespondRequest(BaseModel):
    message: str


class TopicAnalysisRequest(BaseModel):
    pass  # uses session topic from memory


class BlockRequest(BaseModel):
    argument: str
    side: str          # "Aff" or "Neg"
    response_type: str  # "deny", "turn", or "concede_extend"


class ShellRequest(BaseModel):
    type: str           # "theory" or "kritik"
    violation: str      # description of what's being indicted / thesis
    interp: str = ""    # optional pre-written interp or alt


class PhilosophyRequest(BaseModel):
    framework: str       # e.g. "Kant", "Utilitarianism", "Contractualism"
    apply_to_topic: bool = True


class DebriefRequest(BaseModel):
    notes: str           # round notes (freeform)
    side: str            # "Aff" or "Neg"
    result: str          # "win" or "loss"


# ─── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"status": "LD Debate AI API running"}


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.post("/api/topic")
def set_topic(req: TopicRequest):
    """Set the current resolution in session memory."""
    _memory.current_topic = Topic(
        resolution=req.resolution,
        season="2025-2026",
        months="Current",
        year=2026,
    )
    return {"ok": True}


@app.get("/api/session")
def get_session():
    """Return the current session state as JSON."""
    topic_data = None
    if _memory.current_topic:
        topic_data = {
            "resolution": _memory.current_topic.resolution,
            "season": _memory.current_topic.season,
            "months": _memory.current_topic.months,
            "year": _memory.current_topic.year,
        }

    opponent_data = None
    if _memory.opponent_name:
        opponent_data = {
            "name": _memory.opponent_name,
            "school": _memory.opponent_school or "",
            "scouting_notes": _memory.scouting_notes,
        }

    judge_data = None
    if _memory.judge_paradigm:
        j = _memory.judge_paradigm
        judge_data = {
            "name": j.judge_name,
            "type": j.judge_type.value if j.judge_type else None,
            "adaptation_notes": _memory.judge_adaptation_notes,
        }

    return {
        "topic": topic_data,
        "opponent": opponent_data,
        "judge": judge_data,
        "evidence_counts": {
            "aff": len(_memory.aff_evidence),
            "neg": len(_memory.neg_evidence),
            "general": len(_memory.general_evidence),
        },
        "blocks_count": len(_memory.blocks),
    }


@app.post("/api/scout")
def scout_opponent(req: ScoutRequest):
    """Scout an opponent — streams scouting report."""
    agent = get_strategy_agent()

    def run():
        import json
        scouting_data = agent._fetch_opponent_data(req.name, req.school, "hsld25")
        # Only count as "found" if at least one matched team has actual rounds or cites.
        # Index fuzzy-matches can return teams with 0 rounds/cites (e.g. debaters who
        # registered but never disclosed), which would send empty data to the LLM.
        teams_with_data = [
            {
                "debater": t.get("debater", ""),
                "rounds": t.get("rounds", [])[:30],
                "cites": t.get("cites", [])[:15],
            }
            for t in (scouting_data or {}).get("teams", [])
            if t.get("rounds") or t.get("cites")
        ][:2]
        if teams_with_data:
            truncated = {
                "school": scouting_data.get("school", ""),
                "teams": teams_with_data,
            }
            prompt = (
                f"Analyze this opponent's disclosure record and provide a complete scouting report:\n\n"
                f"OPPONENT: {req.name} ({req.school})\n\n"
                f"DISCLOSURE DATA:\n{json.dumps(truncated, indent=2, default=str)}\n\n"
                "Provide:\n1. **Summary**: Who is this debater? Style?\n"
                "2. **Aff Analysis**: What Aff case(s) do they run?\n"
                "3. **Neg Analysis**: What Neg case(s) do they run?\n"
                "4. **Patterns**: Do they switch cases? Any tendencies?\n"
                "5. **Weaknesses**: Based on record, what might they struggle with?\n"
                "6. **Recommended Strategy**: How should we prepare?"
            )
        else:
            prompt = (
                f"I couldn't find disclosure data for {req.name} ({req.school}) on OpenCaselist.\n\n"
                "Provide:\n1. General prep advice for an unknown opponent\n"
                "2. What to expect from circuit vs local schools\n"
                "3. How to adapt in-round without scouting data\n"
                "4. Recommended versatile case selection"
            )
        context = _memory.get_full_context()
        return agent.stream_ask(prompt, context=context)

    return make_streaming_response(run)


@app.post("/api/scout/pov")
def scout_opponent_pov(req: ScoutRequest):
    """Scout what beats an opponent — streams POV analysis."""
    agent = get_strategy_agent()

    def run():
        import json
        scouting_data = agent._fetch_opponent_data(req.name, req.school, "hsld25")
        teams_with_data = [
            {
                "debater": t.get("debater", ""),
                "rounds": t.get("rounds", [])[:30],
                "cites": t.get("cites", [])[:15],
            }
            for t in (scouting_data or {}).get("teams", [])
            if t.get("rounds") or t.get("cites")
        ][:2]
        if teams_with_data:
            truncated = {
                "school": scouting_data.get("school", ""),
                "teams": teams_with_data,
            }
            return agent.scout_opponent_pov(
                opponent_name=req.name,
                school=req.school,
                scouting_data=truncated,
                memory=_memory,
            )
        else:
            # No data found — stream a generic response
            prompt = (
                f"No disclosure data was found for {req.name} ({req.school}) on OpenCaselist. "
                "Provide general advice on:\n"
                "1. How to prepare against an unknown opponent\n"
                "2. What arguments tend to be broadly effective in LD regardless of opponent\n"
                "3. How to identify weaknesses in-round without pre-round scouting\n"
                "4. Theory shells and framework approaches that work well as a default strategy"
            )
            context = _memory.get_full_context()
            return agent.stream_ask(prompt, context=context)

    return make_streaming_response(run)


@app.post("/api/build-case")
def build_case(req: BuildCaseRequest):
    """Build an LD case — streams the case text."""
    agent = get_case_builder_agent()

    # Parse side
    try:
        side = Side(req.side)
    except ValueError:
        side = Side.AFF

    # Parse style
    style_map = {
        "philosophy": DebateStyle.PHIL,
        "phil": DebateStyle.PHIL,
        "larp": DebateStyle.LARP,
        "tricks": DebateStyle.TRICKS,
        "kritik": DebateStyle.K,
        "k": DebateStyle.K,
        "theory": DebateStyle.THEORY,
        "traditional": DebateStyle.TRADITIONAL,
    }
    style = style_map.get(req.style.lower(), DebateStyle.PHIL)

    # Parse judge type
    judge_type = None
    if req.judge_type:
        try:
            judge_type = JudgeType(req.judge_type.lower())
        except ValueError:
            judge_type = None

    # Get the resolution
    resolution = (
        _memory.current_topic.resolution
        if _memory.current_topic
        else "No resolution set — please set a topic first."
    )

    def run():
        from data_pipeline.evidence_retriever import search_all_evidence, format_cards_for_prompt
        real_cards = search_all_evidence(f"{resolution} {style.value} {side.value}", top_n=6)
        evidence_block = format_cards_for_prompt(real_cards, max_cards=5)
        evidence_section = (
            f"\n{evidence_block}\n" if evidence_block
            else "\n[No local evidence index — generate analytically strong arguments.]\n"
        )
        judge_notes = {
            "lay": "LAY judge — write persuasively, avoid jargon, slow and clear.",
            "flow": "FLOW judge — handles speed, technical debate, complex philosophy.",
            "progressive": "PROGRESSIVE judge — open to Ks, theory, tricks, spreading.",
            "traditional": "TRADITIONAL judge — clear value/criterion, logical arguments.",
            "flay": "FLAY judge — flows but prefers accessible arguments, limited speed.",
        }
        judge_note = f"\nJUDGE ADAPTATION: {judge_notes[judge_type.value]}" if judge_type else ""
        pace = "conversational pace" if judge_type and judge_type.value in ("lay", "traditional") else "moderate-to-fast pace"
        word_target = "900 words" if judge_type and judge_type.value in ("lay", "traditional") else "1200-1500 words"
        prompt = (
            f"Build a complete {side.value} case for Lincoln-Douglas debate.\n\n"
            f"RESOLUTION: \"{resolution}\"\nSTYLE: {style.value}\nSKILL LEVEL: advanced{judge_note}\n"
            f"{evidence_section}\n"
            "Generate a COMPLETE competition-ready case with:\n"
            "1. **Pre-Standards / Observations**\n2. **Framework / Standard** (Value + Criterion)\n"
            "3. **Contention 1** — tagline, warrants, evidence cards\n"
            "4. **Contention 2** — same structure\n5. **Underview / Spikes**\n"
            "6. **Strategic Notes** — rebuttal priorities, likely responses\n\n"
            f"Must fit {'6' if side == Side.AFF else '7'} minutes at {pace}. Target {word_target}."
        )
        return agent.stream_ask(prompt, context=_memory.get_full_context() if _memory else "")

    return make_streaming_response(run)


@app.post("/api/strategy")
def get_strategy(req: StrategyRequest):
    """Get strategic advice — streams the recommendation."""
    agent = get_strategy_agent()

    try:
        side = Side(req.side)
    except ValueError:
        side = Side.AFF

    def run():
        prompt = (
            f"Recommend a specific strategy for the {side.value} side.\n"
            f"{_memory.get_full_context() if _memory else ''}\n\n"
            "Provide:\n1. **Case Selection** — which case and why\n"
            "2. **Key Arguments** — 3 most important to win\n"
            "3. **Time Allocation** — how to spend prep time\n"
            "4. **In-Round Focus** — rebuttal and CX priorities\n"
            "5. **Danger Points** — what could go wrong\n"
            "6. **Win Story** — what the ballot looks like"
        )
        return agent.stream_ask(prompt, context=_memory.get_full_context() if _memory else "")

    return make_streaming_response(run)


@app.post("/api/judge")
def analyze_judge(req: JudgeRequest):
    """Analyze a judge paradigm — streams the analysis."""
    agent = get_judge_agent()

    def run():
        prompt = (
            f"Analyze this judge paradigm and provide adaptation advice:\n\n{req.paradigm_text}\n\n"
            "Provide:\n1. **Judge Type** — lay/flow/progressive/traditional/flay\n"
            "2. **Speed** — what speed is appropriate\n"
            "3. **Theory/Tricks** — will they vote on it?\n"
            "4. **Kritiks** — receptive or not?\n"
            "5. **Framework** — how to win the framework debate\n"
            "6. **Case Adaptation** — specific changes to make\n"
            "7. **What to Avoid** — arguments likely to lose"
        )
        return agent.stream_ask(prompt, context=_memory.get_full_context() if _memory else "")

    return make_streaming_response(run)


@app.post("/api/drill/start")
def drill_start(req: DrillStartRequest):
    """Start a drill session — streams the opening exchange."""
    agent = get_drill_agent()

    try:
        side = Side(req.side)
    except ValueError:
        side = Side.AFF

    resolution = (
        _memory.current_topic.resolution
        if _memory.current_topic
        else "Resolved: This is a practice drill. No resolution has been set."
    )

    # Map frontend difficulty values to agent difficulty levels
    difficulty_map = {
        "easy": "beginner",
        "standard": "intermediate",
        "aggressive": "advanced",
    }
    agent_difficulty = difficulty_map.get(req.difficulty, "intermediate")

    def run():
        if req.type == "cx":
            # Get user's case from memory or use a placeholder
            case_text = ""
            if side == Side.AFF and _memory.my_aff_cases:
                case_text = _memory.my_aff_cases[-1].full_text
            elif side == Side.NEG and _memory.my_neg_cases:
                case_text = _memory.my_neg_cases[-1].full_text
            if not case_text:
                case_text = (
                    f"A standard {side.value} case on the resolution: {resolution}"
                )
            return agent.start_cx_drill(
                case_text=case_text,
                side=side,
                difficulty=agent_difficulty,
                memory=_memory,
            )
        else:
            return agent.start_rebuttal_drill(
                resolution=resolution,
                side=side,
                difficulty=agent_difficulty,
                memory=_memory,
            )

    return make_streaming_response(run)


@app.post("/api/drill/respond")
def drill_respond(req: DrillRespondRequest):
    """Send a message in an ongoing drill — streams the coach response."""
    agent = get_drill_agent()

    # Build a minimal conversation history from session memory
    recent_history = _memory.conversation_history[-10:] if _memory.conversation_history else []
    conversation_so_far = "\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in recent_history
    )

    # Track the exchange in memory
    _memory.add_message("user", req.message)

    def run():
        response = agent.continue_cx_drill(
            debater_response=req.message,
            conversation_so_far=conversation_so_far,
            question_number=max(2, len([m for m in _memory.conversation_history if m["role"] == "user"])),
        )
        _memory.add_message("assistant", response)
        return response

    return make_streaming_response(run)


@app.post("/api/topic-analysis")
def topic_analysis(_req: TopicAnalysisRequest):
    """Stream a full topic analysis for the current resolution."""
    agent = get_topic_analysis_agent()
    return make_streaming_response(lambda: agent.analyze_topic(memory=_memory))


@app.post("/api/blocks")
def generate_block(req: BlockRequest):
    """Generate a complete structured block against an argument."""
    agent = get_block_agent()
    return make_streaming_response(
        lambda: agent.generate_block(
            argument=req.argument,
            side=req.side,
            response_type=req.response_type,
            memory=_memory,
        )
    )


@app.post("/api/shells")
def generate_shell(req: ShellRequest):
    """Generate a complete theory or kritik shell."""
    agent = get_shell_agent()
    return make_streaming_response(
        lambda: agent.generate_shell(
            shell_type=req.type,
            violation=req.violation,
            interp=req.interp,
            memory=_memory,
        )
    )


@app.post("/api/philosophy")
def philosophy_coach(req: PhilosophyRequest):
    """Explain a philosophical framework and apply it to the current resolution."""
    agent = get_philosophy_agent()
    return make_streaming_response(
        lambda: agent.explain_framework(
            framework=req.framework,
            apply_to_topic=req.apply_to_topic,
            memory=_memory,
        )
    )


@app.post("/api/debrief")
def post_round_debrief(req: DebriefRequest):
    """Generate a structured post-round debrief."""
    agent = get_debrief_agent()
    return make_streaming_response(
        lambda: agent.debrief_round(
            notes=req.notes,
            side=req.side,
            result=req.result,
            memory=_memory,
        )
    )


@app.post("/api/scout/blocks")
def scout_neg_blocks(req: ScoutRequest):
    """Generate neg blocks against a scouted opponent's known case."""
    agent = get_block_agent()

    def run():
        name = req.name or (_memory.opponent_name or "opponent")
        school = req.school or (_memory.opponent_school or "")
        scouting_notes = _memory.scouting_notes or ""
        resolution = _memory.current_topic.resolution if _memory.current_topic else ""
        prompt = (
            f"Generate complete neg blocks against {name}'s ({school}) known case.\n\n"
            f"Resolution: {resolution}\n\n"
            f"Scouting notes:\n{scouting_notes[:3000] if scouting_notes else 'No scouting data available — generate generic blocks against the most common Aff positions for this resolution.'}\n\n"
            "Produce 3-4 complete neg blocks targeting the specific arguments this opponent runs. "
            "For each: tag line, 2-3 responses with warrants, extension, impact, voting issue."
        )
        return agent.stream_ask(prompt, context=_memory.get_full_context())

    return make_streaming_response(run)


@app.post("/api/case/blocks")
def case_block_file(req: TopicAnalysisRequest):
    """Generate pre-emptive blocks against the most common responses to your built case."""
    agent = get_block_agent()

    def run():
        last_case = None
        if _memory.my_aff_cases:
            last_case = _memory.my_aff_cases[-1].full_text
        elif _memory.my_neg_cases:
            last_case = _memory.my_neg_cases[-1].full_text

        resolution = _memory.current_topic.resolution if _memory.current_topic else ""
        case_snippet = (last_case[:2000] if last_case else f"A standard case for the resolution: {resolution}")

        prompt = (
            f"Generate pre-emptive blocks against the most common responses to this case.\n\n"
            f"Resolution: {resolution}\n\nCase:\n{case_snippet}\n\n"
            "Produce blocks against the 4 most likely attacks on this case. "
            "For each: tag line, deny/turn responses with warrants, extension, impact, voting issue."
        )
        return agent.stream_ask(prompt, context=_memory.get_full_context())

    return make_streaming_response(run)


@app.post("/api/drill/debrief")
def drill_debrief(req: DrillRespondRequest):
    """Auto-debrief after a drill session ends."""
    agent = get_debrief_agent()

    def run():
        recent = _memory.conversation_history[-20:] if _memory.conversation_history else []
        transcript = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in recent)
        notes = f"Drill transcript:\n{transcript}\n\nUser message: {req.message}"
        return agent.debrief_round(notes=notes, side="Aff", result="practice", memory=_memory)

    return make_streaming_response(run)
