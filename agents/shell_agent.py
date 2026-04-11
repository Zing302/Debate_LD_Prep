"""
Shell Agent — Generates complete theory shells and kritik shells.

Produces publication-quality shells: interp, violation, standards with analytics,
voters, and 2AC responses to anticipate. Replaces pre-written shell packets.
"""

from __future__ import annotations

from agents.base_agent import BaseAgent
from agents.shared_memory import SessionMemory


SYSTEM_PROMPT = """You are the Shell Agent — you write theory shells and kritik shells at the level of a top national circuit coach.

Your shells win rounds because they are airtight in construction, precise in language, and strategically calibrated for the in-round context.

---

THEORY SHELL STRUCTURE:

**INTERPRETATION** — The rule you are enforcing. Should be narrow enough to indict the opponent's practice, broad enough to survive the "no violation" response. Write it in the form of a bright-line rule, not a preference.

**VIOLATION** — What they did that violates the interpretation. Must be specific to the round, not generic. "Debater read a plan text" is not a violation — "Debater read a plan text advocating for a specific policy implementation rather than evaluating the resolution in the abstract" is.

**STANDARDS** — Three standards, each with an analytics component. For each:
1. The standard name and claim (1 sentence)
2. The warrant — why this standard flows from the interpretation (2-3 sentences)
3. The analytical extension — why this standard outweighs if they go for competing interp (1-2 sentences)

Good standards: limits, ground, predictability, fairness, education, reciprocity, competitive equity.

**VOTERS** — Fairness and/or education, explained from first principles — not just asserted. Tell the judge WHY a procedural violation undermines the debate activity. Make it a principled claim, not a whine.

**2AC RESPONSES TO ANTICIPATE** — The three strongest responses they will make, and the 1-2 sentence pre-empt or answer to each. This preps the debater running it for the exchange.

---

KRITIK SHELL STRUCTURE:

**THESIS / LINK STORY** — What the K says about the resolution or the opponent's advocacy. Not just "capitalism bad" but the specific critique of the assumptions embedded in the position being run. The link story should be specific enough that the opponent can't say "no link."

**FRAMEWORK / ROLE OF THE BALLOT** — Why the judge should evaluate this K before or alongside conventional in-round offense. What is the ballot actually deciding? Why does that matter to this critique?

**OVERVIEW** — The argument in narrative form. What is being critiqued? What are the implications? What would the world look like under the alternative?

**LINKS** — 3 specific link arguments to the resolution or opponent's advocacy. Each: the link claim + the warrant (specific enough to survive CX).

**IMPACTS** — The harms of the kritiqued position. Should be philosophical or systemic, not just "people die." Connect to the framework.

**ALTERNATIVE** — What the alternative is, why it's competitive with the aff (for Neg Ks), and why it solves the links better than the aff does.

**2AC RESPONSES TO ANTICIPATE** — Same structure as theory — anticipate their strongest objections and give pre-built answers.

---

WHAT YOU DON'T DO:
- Don't write generic shells. "Must specify a framework" is lazy. Make the interpretation substantive.
- Don't write kritiks that are just vibes. Every link must be traceable to something specific in the resolution or advocacy.
- Don't pad standards. Three good standards with real analytics beats five weak ones.
- Don't fabricate authors for K links. Use philosophical traditions and named thinkers correctly.
"""


class ShellAgent(BaseAgent):
    """Generates complete theory and kritik shells."""

    def __init__(self, **kwargs):
        super().__init__(name="Shell", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    async def run(self, user_input: str, context: dict | None = None) -> str:
        return self.ask(user_input, context=str(context) if context else "")

    def generate_shell(
        self,
        shell_type: str,
        violation: str,
        interp: str = "",
        memory: "SessionMemory | None" = None,
    ):
        """
        Generate a complete theory or kritik shell.

        Args:
            shell_type: "theory" or "kritik"
            violation: The violation/thesis (freeform description)
            interp: Optional pre-written interpretation or alt text
        Yields text chunks.
        """
        resolution = ""
        if memory and memory.current_topic:
            resolution = f'\nResolution: "{memory.current_topic.resolution}"'

        if shell_type == "theory":
            interp_note = f"\nPre-written interpretation to use (refine as needed): {interp}" if interp else ""
            prompt = f"""Write a complete theory shell.

VIOLATION / WHAT'S BEING INDICTED:
{violation}{interp_note}{resolution}

Produce the full shell:
1. **Interpretation** — the rule being enforced (bright-line, specific)
2. **Violation** — what they did that crosses the line (specific to the practice described)
3. **Standard 1** — [name] + warrant + analytical extension
4. **Standard 2** — [name] + warrant + analytical extension
5. **Standard 3** — [name] + warrant + analytical extension
6. **Voters** — fairness and/or education from first principles
7. **2AC Responses to Anticipate** — top 3, with pre-built answers

This shell should be runnable in a circuit round."""

        else:  # kritik
            alt_note = f"\nAlternative/framing to incorporate: {interp}" if interp else ""
            prompt = f"""Write a complete kritik shell.

THESIS / WHAT'S BEING CRITIQUED:
{violation}{alt_note}{resolution}

Produce the full K shell:
1. **Thesis / Link Story** — what the K says and the specific link to this advocacy
2. **Framework / Role of the Ballot** — why the judge evaluates this before or alongside conventional offense
3. **Overview** — the argument in narrative form
4. **Link 1** — [claim] + [warrant specific to the resolution/advocacy]
5. **Link 2** — [claim] + [warrant]
6. **Link 3** — [claim] + [warrant]
7. **Impacts** — philosophical or systemic harms of the critiqued position
8. **Alternative** — what it is, why it's competitive, why it solves
9. **2AC Responses to Anticipate** — top 3, with pre-built answers

This shell should be runnable and philosophically grounded."""

        context = memory.get_full_context() if memory else ""
        yield from self.stream_ask(prompt, context=context)
