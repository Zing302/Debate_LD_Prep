"""
Shared Memory — Cross-agent context store for the current prep session.

Holds the current topic, collected evidence, opponent intel, and
judge information so all agents operate on the same data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from data_pipeline.schema import (
    Topic, Case, Card, JudgeParadigm, TeamRecord, Block,
)


@dataclass
class SessionMemory:
    """
    Shared state across all agents for a single prep session.

    This gets populated as agents do their work and is read by
    downstream agents that need the context.
    """

    # ─── Current Topic ────────────────────────────────────────────────
    current_topic: Optional[Topic] = None

    # ─── Evidence Library ─────────────────────────────────────────────
    aff_evidence: list[Card] = field(default_factory=list)
    neg_evidence: list[Card] = field(default_factory=list)
    general_evidence: list[Card] = field(default_factory=list)

    # ─── Cases (user's own + generated) ───────────────────────────────
    my_aff_cases: list[Case] = field(default_factory=list)
    my_neg_cases: list[Case] = field(default_factory=list)

    # ─── Opponent Intel ───────────────────────────────────────────────
    opponent_name: Optional[str] = None
    opponent_school: Optional[str] = None
    opponent_record: Optional[TeamRecord] = None
    opponent_likely_aff: list[str] = field(default_factory=list)
    opponent_likely_neg: list[str] = field(default_factory=list)
    scouting_notes: str = ""

    # ─── Judge Info ───────────────────────────────────────────────────
    judge_paradigm: Optional[JudgeParadigm] = None
    judge_adaptation_notes: str = ""

    # ─── Blocks / Prep-Outs ──────────────────────────────────────────
    blocks: list[Block] = field(default_factory=list)

    # ─── Conversation History ─────────────────────────────────────────
    conversation_history: list[dict[str, str]] = field(default_factory=list)

    def add_message(self, role: str, content: str):
        """Append a message to the conversation history."""
        self.conversation_history.append({"role": role, "content": content})

    def get_topic_summary(self) -> str:
        """Get a text summary of the current topic."""
        if not self.current_topic:
            return "No topic set."
        t = self.current_topic
        return (
            f"Resolution: {t.resolution}\n"
            f"Season: {t.season}, Period: {t.months}\n"
            f"Aff Ground: {t.aff_ground or 'Not analyzed yet'}\n"
            f"Neg Ground: {t.neg_ground or 'Not analyzed yet'}"
        )

    def get_opponent_summary(self) -> str:
        """Get a text summary of opponent intel."""
        if not self.opponent_record:
            return "No opponent scouted."
        r = self.opponent_record
        return (
            f"Opponent: {r.debater_name} ({r.school})\n"
            f"Rounds on file: {len(r.rounds)}\n"
            f"Likely Aff: {', '.join(self.opponent_likely_aff) or 'Unknown'}\n"
            f"Likely Neg: {', '.join(self.opponent_likely_neg) or 'Unknown'}\n"
            f"Notes: {self.scouting_notes}"
        )

    def get_judge_summary(self) -> str:
        """Get a text summary of judge info."""
        if not self.judge_paradigm:
            return "No judge info available."
        j = self.judge_paradigm
        return (
            f"Judge: {j.judge_name}\n"
            f"Type: {j.judge_type.value if j.judge_type else 'Unknown'}\n"
            f"Speed: {j.speed_preference or 'Unknown'}\n"
            f"Theory: {j.theory_preference or 'Unknown'}\n"
            f"Ks: {j.k_preference or 'Unknown'}\n"
            f"Adaptation: {self.judge_adaptation_notes}"
        )

    def get_full_context(self) -> str:
        """Assemble a full context string for agents."""
        parts = [
            "═══ CURRENT SESSION CONTEXT ═══",
            "",
            "── Topic ──",
            self.get_topic_summary(),
            "",
            "── Opponent ──",
            self.get_opponent_summary(),
            "",
            "── Judge ──",
            self.get_judge_summary(),
            "",
            f"── Evidence ──",
            f"Aff cards: {len(self.aff_evidence)}",
            f"Neg cards: {len(self.neg_evidence)}",
            f"General cards: {len(self.general_evidence)}",
            f"Blocks prepared: {len(self.blocks)}",
        ]
        return "\n".join(parts)
