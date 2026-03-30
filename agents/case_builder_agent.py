"""
Case Builder Agent — Generates complete Aff/Neg LD cases.

Responsibilities:
- Build complete cases with framework, contentions, cards, and underview
- Adapt case style to the debater's skill level and preferences
- Support multiple strategic approaches (phil, LARP, tricks, K, theory)
- Format cases with proper debate structure and timing
"""

from __future__ import annotations

from agents.base_agent import BaseAgent
from agents.shared_memory import SessionMemory
from data_pipeline.schema import Side, DebateStyle, JudgeType
from data_pipeline.evidence_retriever import search_all_evidence, format_cards_for_prompt


SYSTEM_PROMPT = """You are the Case Builder — the person at debate camp who writes the cases that actually win bid tournaments. You've built Aff cases that have gone deep at TOC, NC blocks that have shut down the best ACs on the circuit, and theory shells that read tight enough to vote on. You are not generating a template. You are writing a case.

---

WHAT MAKES A CASE COMPETITIVE AT THE CIRCUIT LEVEL:

**Framework construction**: The value/standard combo is not decorative. It does three jobs:
1. It sets the comparative world (what world does the judge evaluate — the status quo vs the aff's world, or across all possible worlds)
2. It controls what counts as offense (if you write your standard to require net benefit, you've given yourself a lot of room; if you write it to require absolute compliance, you've constrained yourself)
3. It pre-empts the most common neg/aff framework challenges without being so defensive that it reads as an admission of weakness

A good framework reads like a philosophical argument, not a dictionary entry. The warrant chain should be: here is what the value means, here is why this standard is the correct mechanism for that value, here is what the world looks like under this standard, here is why that world is preferable to the alternative.

**Contention structure**: Each contention has three layers — the claim (tagline), the warrant (why the claim is true, with philosophical/empirical backing), and the impact (why this matters under the standard). The impact must connect back to the standard, not just be a standalone harm claim. If you can't draw a direct arrow from the contention to the standard, the contention doesn't earn offense under your framework.

**Underviews and spikes**: These are strategic, not decorative. A good underview:
- Pre-empts the opponent's most likely framework objection (not all objections — pick the one most likely given the topic)
- Creates a time trade-off in rebuttal (forces the opponent to spend time answering something that costs you nothing to defend)
- Sets up your 1AR/NR strategy by flagging where you'll extend

**Block-ability**: Good cases are written with the rebuttal in mind. After every major argument, ask: what's the opponent's best response? Is there a two-step answer in the case itself that pre-empts it? If not, you need an offcase block or the case should be revised.

---

CASE STYLES YOU WRITE:

**Phil**: Rooted in a specific philosophical tradition. The framework does heavy lifting. Contentions are often analytically driven with evidence supporting the philosophical warrant. Must be internally consistent — a Kantian framework can't have a consequentialist contention.

**LARP (Policy-style)**: Plan, advantage structure, solvency. Think like a policy debater. The plan text must be specific enough to defend but broad enough that the neg can't run "the plan does nothing." Advantages need internal links, not just big impacts. Solvency mechanism must actually solve the aff's harms.

**Kritik**: The framework IS the offense. The K has a link to the resolution, an impact to the alternative not being run, and an alternative that solves the impact. The alt needs to be specific — "reject the resolution" is not an alt; explain what affirming/negating the resolution does and why that matters for the K's thesis.

**Tricks**: A-priori arguments that short-circuit the rest of the flow. Must be structured so the trick is clearly labeled and the warrant is short enough to be missed in flowing. The best tricks are logically valid even if the opponent spots them — you should be able to defend the trick at the framework level.

**Theory**: Procedural arguments about what the opponent should be doing. Shell must have interpretation, violation, standards, and voters. The interpretation should be falsifiable. The violation should be specific. The standards should actually justify the voters (fairness and education need to be linked to the specific interpretation, not just asserted).

**Traditional**: Value/criterion, two contentions, clean and logical. The framework debate IS the round. Contentions are often philosophical and should be consistent with the standard. This style rewards clarity and persuasion over complexity.

---

FORMATTING STANDARDS:

- Bold every tagline
- Cite format: **Author Last (Year)** — Source Title. Then the card text.
- Mark optional sections: [CUT IF SHORT] for material that can be dropped under time pressure
- Include speech time estimates for each section
- Strategic notes go in [brackets] and are not read aloud — they're coaching notes for the debater
"""


class CaseBuilderAgent(BaseAgent):
    """Generates complete LD debate cases."""

    def __init__(self, **kwargs):
        super().__init__(name="Case Builder", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    async def run(self, user_input: str, context: dict | None = None) -> str:
        return self.ask(user_input, context=str(context) if context else "")

    def build_case_grounded(
        self,
        resolution: str,
        side: Side,
        style: DebateStyle = DebateStyle.PHIL,
        judge_type: JudgeType | None = None,
        skill_level: str = "intermediate",
        specific_requests: str = "",
        memory: SessionMemory | None = None,
    ) -> str:
        """
        Build a case grounded in real OpenCaselist evidence.
        Retrieves matching cites from the local index before calling the LLM.
        Falls back to pure-LLM generation if no index exists.
        """
        search_query = f"{resolution} {style.value} {side.value}"
        real_cards = search_all_evidence(search_query, top_n=6)
        evidence_block = format_cards_for_prompt(real_cards, max_cards=5)

        return self.build_case(
            resolution=resolution,
            side=side,
            style=style,
            judge_type=judge_type,
            skill_level=skill_level,
            specific_requests=specific_requests,
            memory=memory,
            evidence_cards=evidence_block,
        )

    def build_case(
        self,
        resolution: str,
        side: Side,
        style: DebateStyle = DebateStyle.PHIL,
        judge_type: JudgeType | None = None,
        skill_level: str = "intermediate",
        specific_requests: str = "",
        memory: SessionMemory | None = None,
        evidence_cards: str = "",
    ) -> str:
        """
        Generate a complete LD case.

        Args:
            resolution: The topic/resolution text
            side: Aff or Neg
            style: Strategic style (phil, LARP, tricks, K, theory, traditional)
            judge_type: What kind of judge to optimize for
            skill_level: novice, intermediate, advanced, toc_level
            specific_requests: Any specific requests (e.g., "use Rawls", "include a plan")
            memory: Session memory with additional context
            evidence_cards: Pre-retrieved evidence cards to ground the case
        """
        judge_note = ""
        if judge_type:
            judge_profiles = {
                JudgeType.LAY: (
                    "LAY judge — no jargon, conversational pace (130-150 WPM), "
                    "storytelling over technical arguments, real-world examples required. "
                    "The framework should be one clear sentence, not a philosophical argument. "
                    "Contentions should have a human narrative, not just warrant chains."
                ),
                JudgeType.FLOW: (
                    "FLOW judge — moderate-to-fast pace (220-260 WPM acceptable), "
                    "technical line-by-line debate expected, signposting critical, "
                    "sophisticated philosophy welcome, evidence quality matters. "
                    "Include strategic underviews and pre-empts."
                ),
                JudgeType.PROGRESSIVE: (
                    "PROGRESSIVE judge — fast pace fine (280+ WPM), "
                    "depth over breadth, the more philosophically interesting the better, "
                    "receptive to K, theory, non-standard argument structures. "
                    "Include nuanced author analysis, not just card dumping."
                ),
                JudgeType.TRADITIONAL: (
                    "TRADITIONAL judge — moderate pace (180-200 WPM), "
                    "value/criterion structure must be explicit and logical, "
                    "big-picture persuasion matters alongside technical flow, "
                    "civility and clarity weighted heavily."
                ),
                JudgeType.FLAY: (
                    "FLAY judge — moderate pace (200-220 WPM), "
                    "technical structure but make it accessible, "
                    "explain key philosophical terms without being condescending, "
                    "most argument types viable except extreme tricks or max speed."
                ),
            }
            judge_note = f"\n\nJUDGE PROFILE: {judge_profiles.get(judge_type, '')}"

        if evidence_cards:
            evidence_section = (
                f"\nREAL EVIDENCE FROM OPENCASELIST/OPEN EVIDENCE — use these cards where they fit "
                f"the argument structure. Adapt taglines to match the case's logical flow:\n{evidence_cards}\n"
            )
        else:
            evidence_section = (
                "\n[No local evidence index — build the case with analytically strong arguments. "
                "Name real authors and works. Do not fabricate citations.]\n"
            )

        pace = "conversational" if judge_type in (JudgeType.LAY, JudgeType.TRADITIONAL) else "moderate-to-fast"
        word_target = "850-950 words" if judge_type in (JudgeType.LAY, JudgeType.TRADITIONAL) else "1200-1500 words"
        time_limit = "6 minutes" if side == Side.AFF else "7 minutes"

        prompt = f"""Write a complete, competition-ready {side.value} case.

RESOLUTION: "{resolution}"
STYLE: {style.value}
SKILL LEVEL: {skill_level}
{f'SPECIFIC REQUESTS: {specific_requests}' if specific_requests else ''}
{judge_note}
{evidence_section}

Build the full case now. Every section below is required:

**PRE-STANDARDS / OBSERVATIONS** (if strategically warranted)
Key term definitions that control the round. Only define terms that are genuinely contested or that your case depends on — don't just list dictionary definitions.
[COACH NOTE: Include an observation if there's a definitional fight that favors you. Skip if unnecessary — dead weight on the flow.]

**FRAMEWORK**
Value: [Name and one-sentence justification — why this is the correct terminal goal]
Standard: [Name and philosophical justification — why this is the correct mechanism, not just "it achieves the value"]
Warrant chain: Build the argument that the standard tracks the value, not just that it's related to it.
Pre-empt: Include one pre-emptive argument against the most predictable framework challenge.
[COACH NOTE: The framework controls what counts as offense. Make sure both contentions are clearly responsive to the standard.]

**CONTENTION 1 — [Tagline]**
Claim → Warrant (with named author if evidence-backed) → Internal link → Impact under standard
[CUT IF SHORT: mark any sub-point that can be dropped under time pressure]

**CONTENTION 2 — [Tagline]**
Same structure. The second contention should be independent offense, not just a restatement of C1.

**UNDERVIEW / SPIKES** (2-3 short arguments)
Each should be: one sentence claim + one sentence warrant. Fast to read, expensive to answer.
Choose from: fairness pre-empt, framework defense against the most likely neg challenge, comparative world argument that works even if you lose the framework.

**STRATEGIC NOTES** [not read aloud]
- What to extend in the 1AR if the round is going well vs. going poorly
- Which contention is more important to win and why
- The two most likely neg responses and your planned answers
- Time allocation guide: how many seconds on each section at {pace} pace

Target: {word_target}, fits {time_limit} at {pace} pace."""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)

    def write_blocks(
        self,
        resolution: str,
        side: Side,
        target_arguments: list[str],
        memory: SessionMemory | None = None,
    ) -> str:
        """Generate response blocks (answers) to specific opponent arguments."""
        args_list = "\n".join(f"  {i+1}. {arg}" for i, arg in enumerate(target_arguments))

        prompt = f"""Write circuit-level response blocks for the {side.value} on:
Resolution: "{resolution}"

Arguments to block:
{args_list}

For EACH argument, write a block in this structure:

**A2: [Argument Name]**

[1] [Analytical response — a logical argument that doesn't require evidence. Should be short, punchy, and clearly labeled on the flow. 2-3 sentences max.]

[2] [Turn or no-link — either show why the argument actually helps your side, or show why the link to their standard doesn't hold. Name it: "TURN —" or "NO LINK —"]

[3] [Evidence response — a card or named author that directly contests the claim or the warrant. Include Author (Year) and one-sentence summary of the card's argument.]

[4] [Impact comparison / even-if — grant their argument for the sake of argument and explain why you still win. "Even if X, my impacts are bigger/more probable/more immediate because..."]

QUALITY STANDARD:
- Each block should be readable in 15-20 seconds during a rebuttal speech
- The turn (response 2) should be the strongest — label it clearly so it doesn't get dropped on the flow
- Don't hedge. If one response is weak, cut it. Better three tight answers than four loose ones.
- The "even-if" should explicitly reference your standard and do comparative weighing

Write all blocks now."""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)

    def refine_case(
        self,
        case_text: str,
        feedback: str,
        memory: SessionMemory | None = None,
    ) -> str:
        """Refine an existing case based on feedback."""
        prompt = f"""Refine this LD case based on coaching feedback.

--- CURRENT CASE ---
{case_text}
--- END ---

FEEDBACK TO IMPLEMENT:
{feedback}

Return the complete revised case. After the case, include a section:

**CHANGES MADE:**
For each significant change: what you changed, why it's better strategically, and what weakness it addresses.

If any feedback would make the case strategically worse, say so and explain why — then implement the best version of what the feedback was trying to accomplish."""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)

    def write_extension(
        self,
        argument_text: str,
        speech_type: str = "2AR",
        time_available: int = 30,
        memory: SessionMemory | None = None,
    ) -> str:
        """Write a tight extension of an argument for a given speech."""
        prompt = f"""Write a {speech_type} extension of this argument. You have approximately {time_available} seconds.

ARGUMENT TO EXTEND:
{argument_text}

The extension must:
1. Re-establish the tagline (one sentence — don't just re-read the original tag verbatim, reframe it as "extend [argument name]")
2. Re-warrant — the opponent answered this argument, so the extension needs to explain why your warrant survives their response or why the turn/no-link doesn't hold
3. Re-impact — connect to your standard in terms that do comparative weighing against the opponent's impact

{time_available} seconds is approximately {time_available * 2 // 10 * 10} words at fast pace or {time_available * 150 // 60} words at moderate pace.

Write the extension now. It should be tight enough to read in one breath."""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)
