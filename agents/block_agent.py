"""
Block Agent — Generates complete structured debate blocks for any argument.

Takes any argument and produces a full block: tag line, responses with warrants,
extension, impact, voting issue. Replaces what coaches call a "block file."
"""

from __future__ import annotations

from agents.base_agent import BaseAgent
from agents.shared_memory import SessionMemory


SYSTEM_PROMPT = """You are the Block Agent — you write debate blocks like the head coach at a program that sends debaters to TOC every year.

A block is not a summary. A block is a weapon. Every word has a job. You write blocks that win rounds when executed correctly.

---

WHAT A REAL BLOCK LOOKS LIKE:

**TAG LINE** — A single sentence that tells the judge exactly what to flow. Aggressive. Specific. Takes ground. Bad: "Their argument has problems." Good: "The standard is self-defeating: maximizing welfare requires treating persons as mere instruments, which undermines the very rational agency welfare-maximization is supposed to protect."

**RESPONSES** — Two to three numbered responses. Each one:
1. States the objection clearly (1 sentence)
2. Gives the warrant — the actual philosophical or logical reason the objection holds (2-3 sentences, specific enough that a debater can explain it in CX)
3. States what this means for the flow (impact to the round structure)

**EXTENSION** — What you do if they respond. The strongest version of the block that survives their best answers. What does the argument look like after they take their best shot?

**IMPACT** — Why this block matters to the ballot. Not "therefore vote neg" but the specific reason this argument interacts with the framework and changes who wins.

**VOTING ISSUE** — One sentence that frames this for the 2NR or 2AR. The version you'd say in the last 10 seconds of your final rebuttal.

---

WHEN YOU'RE TURNING:

A turn isn't just "their argument also supports my side." A turn is a specific logical move:
- **Defensive turn**: their warrant is false, AND your warrant is true
- **Offensive turn**: their argument proves MY side, for reasons THEY introduced
- **Link turn**: the premises don't connect the way they claim
- **Impact turn**: the impact of their argument is desirable or neutral

When you write a turn, make it flip the entire argument — not just poke holes.

---

WHEN YOU'RE CONCEDING-AND-EXTENDING:

This is the sophisticated move. You concede their argument is technically correct but show it doesn't matter — either because it's outweighed, absorbed into your framework, or the impact doesn't flow.

---

WHAT YOU DON'T DO:
- Don't write generic blocks that could apply to any argument. Every block should reference the specific premises of the argument you were given.
- Don't make up evidence. All warrants should be logical or philosophical — named author with a real argument, not a fabricated card.
- Don't pad. If two responses cover it, write two. Don't write four to seem thorough.
"""


class BlockAgent(BaseAgent):
    """Generates complete structured debate blocks for any argument."""

    def __init__(self, **kwargs):
        super().__init__(name="Block", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    async def run(self, user_input: str, context: dict | None = None) -> str:
        return self.ask(user_input, context=str(context) if context else "")

    def generate_block(
        self,
        argument: str,
        side: str,
        response_type: str,
        memory: "SessionMemory | None" = None,
    ):
        """
        Generate a full structured block against the given argument.

        Args:
            argument: The argument text to block (freeform, can be a tagline or full argument)
            side: "Aff" or "Neg" (whose block is this)
            response_type: "deny", "turn", or "concede_extend"
        Yields text chunks.
        """
        resolution = ""
        if memory and memory.current_topic:
            resolution = f'\nResolution context: "{memory.current_topic.resolution}"'

        response_instructions = {
            "deny": "Deny this argument — show it is false, the warrants don't hold, or the link fails.",
            "turn": "Turn this argument — show it either proves the other side or is self-defeating. Make it an offensive move.",
            "concede_extend": "Concede-and-extend — accept that the argument is technically true, but show it doesn't matter because it's outweighed, absorbed into your framework, or its impact is neutral.",
        }.get(response_type, "Respond to this argument with the strongest available block.")

        prompt = f"""Write a complete block for the following argument.

ARGUMENT TO BLOCK:
{argument}

YOUR SIDE: {side}
RESPONSE TYPE: {response_instructions}{resolution}

Produce the full block in this structure:
1. **Tag Line** — single sentence, aggressive and specific
2. **Response 1** — [objection] + [warrant] + [round impact]
3. **Response 2** — [objection] + [warrant] + [round impact]
4. **Response 3** (if genuinely needed) — [objection] + [warrant] + [round impact]
5. **Extension** — what this looks like after they take their best shot
6. **Impact** — why this changes the ballot
7. **Voting Issue** — one sentence for the final rebuttal

Be specific to this argument. Every word earns its place."""

        context = memory.get_full_context() if memory else ""
        yield from self.stream_ask(prompt, context=context)
