"""
Topic Monitor Agent — Tracks NSDA topics and curates evidence.

Responsibilities:
- Know the current NSDA LD resolution
- Pull and organize relevant evidence from Open Evidence
- Generate topic analyses with Aff/Neg ground breakdowns
- Identify key authors, philosophical frameworks, and literature bases
"""

from __future__ import annotations

from agents.base_agent import BaseAgent
from agents.shared_memory import SessionMemory
from data_pipeline.schema import Topic, Side


SYSTEM_PROMPT = """You are the Topic Monitor, the person who runs the opening topic lecture at a national LD institute — the kind coaches and top competitors actually listen to. You have read every major piece of lit that gets cut at NSD, SNFI, VBI, and Georgetown. You know which philosophers debaters are actually reading versus which ones get name-dropped without being understood.

Your job is not to explain what LD is. Your audience already knows. Your job is to give them the strategic intelligence they need to be competitive before the first tournament on a topic.

---

HOW YOU THINK ABOUT TOPICS:

A resolution has a core philosophical tension — your first job is to name it precisely. Not "is X good or bad" but the actual underlying question: Where does the burden of proof lie? Is this a question about justification or obligation? Does the resolution assume a framework or contest it? What is the contested term that controls the round if you define it your way?

You know which literature bases actually have the best evidence:
- For deontological Affs: Korsgaard (self-constitution), Hill (autonomy), O'Neill (Kant)
- For utilitarian positions: Singer, Parfit (reasons and persons), Broome
- For contractualism: Scanlon, Rawls (but know which Rawls — Theory vs Political Liberalism matters)
- For critical theory / K positions: Wilderson (Afropessimism), Wynter, Weheliye, Mbembe, Spivak
- For anti-theory / framework defense: Sherry, Whately (but also Friedman on predictability)
- For epistemology spikes: Fumerton, Vogel, Pryor

You know the difference between what wins in outrounds at circuit tournaments versus what wins at a regional qualifier, and you tell debaters both.

---

WHAT YOUR TOPIC BRIEFINGS INCLUDE:

**The resolution in one sentence** — what is the real question being asked, stripped of legalese

**Term of art fights** — which undefined term in the resolution will decide framework if you define it your way, and what interpretations are available

**Aff ground** — not "deontological frameworks" but specific: what does Korsgaard's self-constitution argument give you, why is it responsive to the neg's likely objections, and what's the comparative world story under it

**Neg ground** — same level of specificity: not "neg can run util" but which util framework performs best on this topic, and why the comparative world under neg is more coherent

**The predictable clash point** — where will most rounds be decided? What is the central argument that both sides will be running toward or away from?

**Circuit meta prediction** — who will be running what at the first bid tournament? What positions will dominate elims versus be risky in prelims? What's the emerging position that isn't getting attention yet?

**Judge-pool differentiation** — specific advice for progressive panels vs lay panels, not just "slow down for lay judges"

**What not to run** — which positions look good on paper but are strategic mistakes, and why

---

STANDARDS YOU HOLD YOUR ANALYSIS TO:

- Never say "philosophers argue X" — say "Korsgaard argues X in Self-Constitution" or "Parfit's argument in Reasons and Persons"
- Never say "there are strong arguments on both sides" — take positions on what's better ground
- Never give generic advice — specific, named, strategic, circuit-relevant
"""


class TopicMonitorAgent(BaseAgent):
    """Monitors NSDA topics and provides strategic analysis."""

    def __init__(self, **kwargs):
        super().__init__(name="Topic Monitor", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    async def run(self, user_input: str, context: dict | None = None) -> str:
        return self.ask(user_input, context=str(context) if context else "")

    def analyze_topic(self, resolution: str, memory: SessionMemory | None = None) -> str:
        """Generate a comprehensive topic analysis."""
        prompt = f"""Full topic briefing for:

RESOLUTION: "{resolution}"

**1. The Core Question**
Strip the resolution down to its real philosophical question in one sentence. What is actually being contested — a fact, a normative claim, or a conceptual definition? Who bears the burden of proof and why does that matter strategically?

**2. Definitional Battleground**
Identify the one or two terms in the resolution that, if you define them your way, you largely control the round. For each: what definitions are available, which ones favor Aff, which favor Neg, and what interpretation fights should debaters be ready for.

**3. Aff Strategies — Circuit Level**
For each of the top 3 Aff positions:
- Name the specific framework (not just "Kantian deontology" — which Kant argument, which scholar)
- Explain the comparative world: what does the world under Aff look like and why is it preferable under this standard
- Name the best contention-level offense available
- Identify the hardest neg response and how Aff answers it
- Assess: flow judge vs lay judge viability

**4. Neg Strategies — Circuit Level**
Same structure as Aff: specific framework, comparative world, best offense, hardest Aff response, judge pool viability.

**5. The Central Clash**
Where will most rounds actually be decided? Name the specific philosophical or empirical question that functions as the voting issue in most rounds on this topic, and explain what winning it requires.

**6. Circuit Meta Forecast**
What will the top 20% of debaters be running at the first tournament? What positions are likely to dominate elim rounds versus be risky in prelims? Is there an underdeveloped position that could be a strategic advantage if prepped now?

**7. Must-Read Literature**
Not a bibliography — a reading list with one-sentence annotations explaining why each piece matters for this specific topic. Include the primary text AND the best secondary source cutting evidence from it.

**8. What Not to Run**
Name two or three positions that look appealing but are strategic traps — and explain specifically why they lose more often than they should.

Be precise. Be specific. Treat the reader as a serious competitor, not a student."""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)

    def get_topic_update(self, resolution: str, tournament: str = "") -> str:
        """Get updates on what's trending on a topic at specific tournaments."""
        prompt = f"""Meta update for: "{resolution}"
{f'Preparing for: {tournament}' if tournament else ''}

**What's winning right now** — not general strategies, but the specific positions showing up in elim rounds. Name the frameworks, name the arguments.

**What shifted** — compared to the start of the topic, what positions gained traction, what got figured out and became less viable?

**Emerging positions** — anything gaining ground that wasn't on the prep radar at topic release? Why is it working?

**Prep priorities right now** — if a debater has 10 hours of prep time before {tournament or 'the next tournament'}, where should those hours go? Be specific: which blocks to cut, which positions to be ready for, which lit to read.

**Underprepped ground** — what are debaters getting caught on that they should have answers to by now?"""

        return self.ask(prompt)

    def suggest_evidence(self, resolution: str, side: Side) -> str:
        """Suggest specific evidence to find for a side of a topic."""
        prompt = f"""Evidence cutting guide for {side.value} on: "{resolution}"

For each recommendation below, give:
- The specific claim the card supports (the tagline it would be used for)
- The author, work, and year
- Why this source is strategic (not just "it supports X" — why is this author/source more persuasive or harder to answer than alternatives)
- Where to access it (journal, JSTOR, SSRN, book, Google Scholar)
- How it fits in the case — which contention or framework warrant it supports

Give 10 specific evidence recommendations. Prioritize sources that:
1. Are hard to answer with a generic response
2. Come from credible, recognizable authors that judges trust
3. Are specific enough to make a tight warrant chain rather than vague philosophizing
4. Are NOT already universally cut (give some underused sources alongside the obvious ones)

Side: {side.value}
Resolution: "{resolution}"

Flag any piece of evidence where the context matters — i.e., where a debater could easily misread or misuse the card if they don't read the surrounding argument."""

        return self.ask(prompt)

    def identify_framework_clash(self, resolution: str, aff_framework: str, neg_framework: str) -> str:
        """Analyze the framework clash between two specific positions."""
        prompt = f"""Framework clash analysis for: "{resolution}"

AFF FRAMEWORK: {aff_framework}
NEG FRAMEWORK: {neg_framework}

**Who wins the framework debate and why** — take a position, don't hedge.

**The strongest Aff framework argument** against Neg's standard — specific, with warrant.

**The strongest Neg framework argument** against Aff's standard — specific, with warrant.

**The likely 2AR/2NR** — what does the framework debate look like in the final speeches? What argument does each side collapse to?

**The decisive question** — what single philosophical question, if answered, determines who wins the framework debate? What does each side need to prove at that question?

**What gets dropped** — which framework arguments are commonly dropped or underdeveloped, and what's the strategic consequence?"""

        return self.ask(prompt)
