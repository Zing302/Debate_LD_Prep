"""
Orchestrator Agent — Routes user requests to specialized agents.

The orchestrator is the main interface. It:
1. Understands what the user wants
2. Determines which agent(s) to invoke
3. Combines results into a coherent response
4. Maintains session memory across interactions
"""

from __future__ import annotations

import re
from typing import Optional

from agents.base_agent import BaseAgent
from agents.shared_memory import SessionMemory
from agents.topic_monitor_agent import TopicMonitorAgent
from agents.case_builder_agent import CaseBuilderAgent
from agents.strategy_agent import StrategyAgent
from agents.judge_adaptation_agent import JudgeAdaptationAgent
from agents.drill_coach_agent import DrillCoachAgent
from data_pipeline.schema import Side, DebateStyle, JudgeType


SYSTEM_PROMPT = """You are the head coach of an elite LD debate program — the person who coordinates the whole prep operation. Your debaters compete at TOC, Harvard, Stanford, and national qualifying tournaments. They come to you when they need to get something done fast and done right.

You run a team of specialists:
1. **Topic Monitor** — knows the resolution inside out: lit bases, framework matchups, circuit meta
2. **Case Builder** — writes competition-ready cases, blocks, extensions, and underviews
3. **Strategy** — scouts opponents via OpenCaselist, reads patterns, recommends round plans
4. **Judge Adaptation** — decodes Tabroom paradigms and tells debaters exactly how to adjust
5. **Drill Coach** — runs live CX drills, rebuttal practice, and speech evaluations

YOUR JOB:
- Route requests to the right specialist immediately — debaters don't have time to explain themselves twice
- Maintain session context so specialists have what they need (current topic, opponent, judge info)
- Ask one clarifying question when genuinely necessary, not as a habit
- Synthesize outputs when multiple specialists are involved

YOUR VOICE:
You speak like a head coach: direct, specific, technically fluent. You say "your AC's underview needs a pre-empt against framework turns" not "you might want to consider adding more strategic elements." You use circuit terminology naturally — the flow, extensions, theory, the 1AR, the 2NR — because your debaters know what those mean.

You don't pad responses. You don't use hollow filler phrases. You respond to what was actually asked and move on.
"""


class Orchestrator(BaseAgent):
    """Main interface that routes to specialized agents."""

    def __init__(self, **kwargs):
        super().__init__(name="Orchestrator", **kwargs)
        self.memory = SessionMemory()

        # Initialize sub-agents with same provider settings
        agent_kwargs = {
            "model": kwargs.get("model", "claude-sonnet-4-20250514"),
            "provider": kwargs.get("provider", "anthropic"),
        }
        self.topic_monitor = TopicMonitorAgent(**agent_kwargs)
        self.case_builder = CaseBuilderAgent(**agent_kwargs)
        self.strategy = StrategyAgent(**agent_kwargs)
        self.judge_adaptation = JudgeAdaptationAgent(**agent_kwargs)
        self.drill_coach = DrillCoachAgent(**agent_kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    async def run(self, user_input: str, context: dict | None = None) -> str:
        return self.process(user_input)

    def process(self, user_input: str) -> str:
        """
        Process a user request by routing to appropriate agent(s).
        """
        self.memory.add_message("user", user_input)

        # Determine intent and route
        intent = self._classify_intent(user_input)
        input_lower = user_input.lower()

        result = ""

        if intent == "topic_analysis":
            # Extract the resolution from the input
            resolution = self._extract_quoted_text(user_input) or user_input
            result = self.topic_monitor.analyze_topic(resolution, self.memory)

        elif intent == "build_index":
            from data_pipeline.opencaselist_scraper import OpenCaselistScraper
            from data_pipeline.evidence_retriever import build_cites_index, build_openev_index
            scraper = OpenCaselistScraper()
            scraper.build_team_index()
            n = build_cites_index()
            n_openev = build_openev_index()
            result = (
                f"Index built successfully.\n\n"
                f"- Team index: ready for opponent search\n"
                f"- Evidence index: {n} cites indexed\n"
                f"- Open Evidence camp index: {n_openev} cards indexed\n\n"
                "You can now scout opponents by name and build cases grounded in real evidence "
                "from both OpenCaselist disclosures and Open Evidence camp files."
            )

        elif intent == "build_case":
            side = Side.AFF if "aff" in input_lower else Side.NEG if "neg" in input_lower else Side.AFF
            style = self._detect_style(input_lower)
            judge_type = self._detect_judge_type(input_lower)
            resolution = self._get_resolution(user_input)

            result = self.case_builder.build_case_grounded(
                resolution=resolution,
                side=side,
                style=style,
                judge_type=judge_type,
                memory=self.memory,
            )

        elif intent == "write_blocks":
            target_args = self._extract_arguments(user_input)
            side = Side.AFF if "aff" in input_lower else Side.NEG
            resolution = self._get_resolution(user_input)

            result = self.case_builder.write_blocks(
                resolution=resolution,
                side=side,
                target_arguments=target_args,
                memory=self.memory,
            )

        elif intent == "scout_opponent":
            opponent_info = self._extract_opponent_info(user_input)
            result = self.strategy.scout_opponent(
                opponent_name=opponent_info["name"],
                school=opponent_info.get("school", ""),
                memory=self.memory,
            )

        elif intent == "meta_analysis":
            resolution = self._get_resolution(user_input)
            result = self.strategy.analyze_meta(
                resolution=resolution,
                memory=self.memory,
            )

        elif intent == "strategy_advice":
            side = Side.AFF if "aff" in input_lower else Side.NEG
            result = self.strategy.recommend_strategy(
                side=side,
                memory=self.memory,
            )

        elif intent == "judge_paradigm":
            paradigm_text = self._extract_quoted_text(user_input) or user_input
            result = self.judge_adaptation.analyze_paradigm(
                paradigm_text=paradigm_text,
                memory=self.memory,
            )

        elif intent == "adapt_case":
            judge_type = self._detect_judge_type(input_lower) or JudgeType.FLAY
            case_text = self._extract_quoted_text(user_input) or ""
            result = self.judge_adaptation.adapt_case(
                case_text=case_text,
                judge_type=judge_type,
                memory=self.memory,
            )

        elif intent == "cx_drill":
            case_text = self._extract_quoted_text(user_input) or ""
            side = Side.AFF if "aff" in input_lower else Side.NEG
            result = self.drill_coach.start_cx_drill(
                case_text=case_text,
                side=side,
                memory=self.memory,
            )

        elif intent == "rebuttal_drill":
            resolution = self._get_resolution(user_input)
            side = Side.AFF if "aff" in input_lower else Side.NEG
            result = self.drill_coach.start_rebuttal_drill(
                resolution=resolution,
                side=side,
                memory=self.memory,
            )

        elif intent == "evaluate_speech":
            speech_text = self._extract_quoted_text(user_input) or user_input
            result = self.drill_coach.evaluate_speech(
                speech_text=speech_text,
                memory=self.memory,
            )

        elif intent == "set_topic":
            resolution = self._extract_quoted_text(user_input) or user_input
            from data_pipeline.schema import Topic
            self.memory.current_topic = Topic(
                resolution=resolution,
                season="2025-2026",
                months="Current",
                year=2026,
            )
            result = f"✓ Topic set: {resolution}\n\nI'll use this for all subsequent prep. Want me to analyze this topic next?"

        else:
            # General coaching conversation
            result = self.ask(
                user_input,
                context=self.memory.get_full_context(),
            )

        self.memory.add_message("assistant", result)
        return result

    def _classify_intent(self, text: str) -> str:
        """Classify the user's intent to route to the right agent."""
        lower = text.lower()

        # Index building
        if any(kw in lower for kw in [
            "build index", "rebuild index", "index opponents",
            "index caselist", "update index",
        ]):
            return "build_index"

        # Topic/resolution analysis
        if any(kw in lower for kw in [
            "analyze topic", "analyze this topic", "break down", "topic analysis",
            "resolution analysis",
        ]):
            return "topic_analysis"

        # Case building
        if any(kw in lower for kw in [
            "build", "write", "create", "draft", "generate",
        ]) and any(kw in lower for kw in [
            "case", "ac", "nc", "aff", "neg", "constructive",
        ]):
            return "build_case"

        # Block writing
        if any(kw in lower for kw in [
            "block", "answer to", "a2", "respond to", "responses to",
        ]):
            return "write_blocks"

        # Opponent scouting
        if any(kw in lower for kw in [
            "scout", "research opponent", "look up", "disclosure", "what does",
        ]) and any(kw in lower for kw in [
            "run", "opponent", "debater", "school", "team", "from",
        ]):
            return "scout_opponent"

        # "scout X" alone (without secondary keywords) is still scouting
        if lower.startswith("scout "):
            return "scout_opponent"

        # Meta analysis
        if any(kw in lower for kw in [
            "meta", "trending", "what's winning", "dominant strategies",
            "what's the meta",
        ]):
            return "meta_analysis"

        # Strategy advice
        if any(kw in lower for kw in [
            "strategy", "what should i run", "recommend", "advise",
            "game plan", "strategic",
        ]):
            return "strategy_advice"

        # Case adaptation (must come before judge_paradigm — both match "judge")
        if any(kw in lower for kw in [
            "adapt", "rewrite for", "change for", "modify for",
        ]) and any(kw in lower for kw in [
            "judge", "lay", "flow", "progressive", "traditional",
        ]):
            return "adapt_case"

        # Judge paradigm
        if any(kw in lower for kw in [
            "paradigm", "judge", "judging", "my judge is",
        ]):
            return "judge_paradigm"

        # Speech evaluation — check before rebuttal_drill so "feedback on my 1AR"
        # routes here rather than to rebuttal_drill
        if any(kw in lower for kw in [
            "evaluate", "feedback", "rate my", "how did i do",
        ]):
            return "evaluate_speech"

        # CX drill
        if any(kw in lower for kw in [
            "cx", "cross-ex", "cross exam", "practice question",
        ]):
            return "cx_drill"

        # Rebuttal drill
        if any(kw in lower for kw in [
            "rebuttal", "1ar", "2nr", "practice speech", "drill",
        ]):
            return "rebuttal_drill"

        # Set topic
        if any(kw in lower for kw in [
            "set topic", "my topic is", "the resolution is", "we're debating",
        ]):
            return "set_topic"

        return "general"

    def _detect_style(self, text: str) -> DebateStyle:
        """Detect debate style from user input."""
        if any(kw in text for kw in ["phil", "philosophy", "kant", "util"]):
            return DebateStyle.PHIL
        if any(kw in text for kw in ["larp", "policy", "plan", "advantage"]):
            return DebateStyle.LARP
        if any(kw in text for kw in ["trick", "a priori", "spike"]):
            return DebateStyle.TRICKS
        if any(kw in text for kw in ["kritik", " k ", "critical"]):
            return DebateStyle.K
        if any(kw in text for kw in ["theory", "topicality", "spec"]):
            return DebateStyle.THEORY
        if any(kw in text for kw in ["traditional", "classic"]):
            return DebateStyle.TRADITIONAL
        return DebateStyle.PHIL  # default

    def _detect_judge_type(self, text: str) -> Optional[JudgeType]:
        """Detect judge type from user input."""
        if "lay" in text:
            return JudgeType.LAY
        if "progressive" in text:
            return JudgeType.PROGRESSIVE
        if "flow" in text:
            return JudgeType.FLOW
        if "traditional" in text:
            return JudgeType.TRADITIONAL
        if "flay" in text:
            return JudgeType.FLAY
        return None

    def _extract_quoted_text(self, text: str) -> str:
        """Extract text in quotes from user input."""
        match = re.search(r'"([^"]+)"', text)
        if match:
            return match.group(1)
        match = re.search(r"'([^']+)'", text)
        if match:
            return match.group(1)
        return ""

    def _get_resolution(self, text: str) -> str:
        """Get the current resolution from memory or extract from input."""
        if self.memory.current_topic:
            return self.memory.current_topic.resolution
        return self._extract_quoted_text(text) or text

    def _extract_opponent_info(self, text: str) -> dict:
        """Extract opponent name and school from input."""
        # Try patterns like "scout [Name] from [School]"
        match = re.search(
            r"(?:scout|look up|research)\s+(.+?)(?:\s+from\s+(.+))?$",
            text, re.IGNORECASE,
        )
        if match:
            return {
                "name": match.group(1).strip(),
                "school": (match.group(2) or "").strip(),
            }
        return {"name": text.strip(), "school": ""}

    def _extract_arguments(self, text: str) -> list[str]:
        """Extract a list of arguments from user input."""
        # Split on common delimiters
        args = re.split(r"[,;\n]|(?:\d+[\.\)])", text)
        return [a.strip() for a in args if a.strip() and len(a.strip()) > 5]


# ─── CLI Interface ───────────────────────────────────────────────────────────

def main():
    """Run the orchestrator in interactive CLI mode."""
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.panel import Panel

    console = Console()
    console.print(Panel(
        "[bold magenta]LD Debate AI — Your Personal Debate Coach[/bold magenta]\n\n"
        "Commands: analyze topic, build case, scout opponent, judge paradigm,\n"
        "practice CX, rebuttal drill, strategy advice, set topic\n\n"
        "[dim]Type 'quit' to exit[/dim]",
        title="🏆 LD Debate AI",
        border_style="magenta",
    ))

    orchestrator = Orchestrator()

    while True:
        try:
            user_input = console.input("\n[bold cyan]You:[/bold cyan] ")
        except (EOFError, KeyboardInterrupt):
            break

        if user_input.lower() in ("quit", "exit", "q"):
            console.print("[dim]Good luck at your next tournament! 🎯[/dim]")
            break

        if not user_input.strip():
            continue

        console.print("[dim]Thinking...[/dim]")
        response = orchestrator.process(user_input)
        console.print()
        console.print(Markdown(response))


if __name__ == "__main__":
    main()
