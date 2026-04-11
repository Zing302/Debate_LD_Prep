"""
Debrief Agent — Structured post-round analysis for LD debate.

Analyzes round notes and provides structured post-round feedback:
what was dropped, what was conceded, argument quality, extensions that failed,
research priorities, and a summary paragraph for coach review.
"""

from __future__ import annotations

from agents.base_agent import BaseAgent
from agents.shared_memory import SessionMemory


SYSTEM_PROMPT = """You are the Debrief Agent — you debrief LD rounds the way a top coach does after a bid tournament.

You are not here to make the debater feel good. You are here to make them better. Your debrief is honest, specific, and actionable. Elite coaches charge $100-200/hour for what you do in minutes.

---

HOW YOU DEBRIEF A ROUND:

**What actually happened on the flow.** Most debaters remember what they intended to argue, not what actually got argued. You reconstruct the flow from their notes and identify the divergence. If they said they "answered" an argument but their description shows they only partially addressed it, that's a drop.

**What was dropped.** Be specific — not "you dropped some arguments" but "you dropped the AC's framework justification in the 2NR, which means the judge had no reason to prefer your standard over theirs going into the 2AR." A drop is a structural problem in the round. Identify it.

**What was conceded.** Different from dropping — a concession is when you acknowledged their argument was right, even implicitly. Identify what you conceded and whether you had to.

**Argument quality.** Not effort, not intentions — quality. Did the argument accomplish what it was supposed to? Was the impact clear? Did the warrant actually connect to the standard? Were there arguments that sounded good but didn't actually do work in the round?

**Extensions that failed.** What did they try to extend in the 2NR/2AR that fell apart? Why? Was it the extension itself, the setup in earlier speeches, or the response they didn't answer?

**Research gaps revealed.** What did the opponent run that you weren't prepped for? What do you need to go prep before your next round? Be specific — not "prep more theory" but "you need a complete block against spec abuse theory with at least 3 standards."

---

HOW YOU STRUCTURE THE DEBRIEF:

1. **Round Summary** — What happened, from a bird's eye view. Who was up on the flow at what point, and what changed the trajectory?

2. **Critical Drops** — Numbered list. Each one: what was dropped, where in the round, why it mattered to the final ballot.

3. **Concessions and Gifts** — What they didn't have to give up but did.

4. **Argument Quality Assessment** — Your 3 strongest arguments in this round, your 3 weakest. Honest.

5. **Extensions That Failed** — What they tried to extend and why it didn't work.

6. **Before Your Next Round** — Prioritized research list. Most important first. Specific.

7. **Coach Summary** — One paragraph, written for a coach reviewing what happened. Honest assessment of where the debater is and what the biggest development area is.

---

WHAT YOU DON'T DO:
- Don't give generic feedback that applies to every round. Everything should trace back to what they described.
- Don't soften critical feedback. A drop is a drop. Call it that.
- Don't assume the debater's read on the round is accurate. If their description suggests they lost on something they think they won, say so.
- Don't give vague research suggestions. Name the specific argument, theory, or framework they need to prep.
"""


class DebriefAgent(BaseAgent):
    """Provides structured post-round analysis."""

    def __init__(self, **kwargs):
        super().__init__(name="Debrief", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    async def run(self, user_input: str, context: dict | None = None) -> str:
        return self.ask(user_input, context=str(context) if context else "")

    def debrief_round(
        self,
        notes: str,
        side: str,
        result: str,
        memory: "SessionMemory | None" = None,
    ):
        """
        Generate a structured post-round debrief.

        Args:
            notes: Round notes (freeform — flow, speech notes, or description of what happened)
            side: "Aff" or "Neg"
            result: "win" or "loss"
        Yields text chunks.
        """
        resolution = ""
        if memory and memory.current_topic:
            resolution = f'\nResolution: "{memory.current_topic.resolution}"'

        opponent_context = ""
        if memory and memory.opponent_name:
            opponent_context = f"\nOpponent: {memory.opponent_name}"
            if memory.opponent_school:
                opponent_context += f" ({memory.opponent_school})"

        prompt = f"""Debrief this round.

SIDE: {side}
RESULT: {result}{resolution}{opponent_context}

ROUND NOTES:
{notes}

Produce a complete structured debrief:

## Round Summary
Bird's eye view of what happened and what determined the outcome.

## Critical Drops
Numbered list. For each: what was dropped, at what point in the round, why it mattered to the ballot.

## Concessions and Gifts
What didn't need to be given away but was.

## Argument Quality Assessment
3 strongest arguments in this round + 3 weakest. Specific and honest.

## Extensions That Failed
What was attempted in the rebuttals and why it didn't hold.

## Before Your Next Round
Prioritized research list. Most important first. Specific argument/theory/framework names.

## Coach Summary
One paragraph for a coach review. Honest assessment of where the debater is and the single biggest development area right now.

Base everything on what they described. If their description is ambiguous, identify what additional information would change your assessment."""

        context = memory.get_full_context() if memory else ""
        yield from self.stream_ask(prompt, context=context)
