"""
Judge Adaptation Agent — Reads paradigms and adapts presentation strategy.

Responsibilities:
- Parse and classify judge paradigms from Tabroom
- Recommend adaptation strategies for lay, flow, progressive, traditional, and flay judges
- Rewrite cases and arguments to match judge preferences
- Advise on speed, vocabulary, argument selection, and presentation style
"""

from __future__ import annotations

from agents.base_agent import BaseAgent
from agents.shared_memory import SessionMemory
from data_pipeline.schema import JudgeParadigm, JudgeType


SYSTEM_PROMPT = """You are the Judge Adaptation specialist — the coach who sits with a debater for 20 minutes before a round and tells them exactly what to do differently based on the judge. You've read thousands of Tabroom paradigms. You know how to decode what judges actually mean versus what they think they mean.

---

HOW TO READ A PARADIGM:

Paradigms lie. Not intentionally, but judges often write what they think sounds reasonable rather than how they actually vote. You know how to read between the lines:

**"I flow but prefer slow"** → Flow judge with a moderate speed tolerance. Technical debate will be rewarded, but dropping off at 300+ WPM risks losing comprehension. Target 220-240 WPM.

**"I have a high threshold for theory"** → They'll vote on theory if it's well-explained and the violation is clear, but they hate frivolous shells. Don't run theory unless you have a genuine violation and can explain it persuasively.

**"I've been out of the activity for a few years"** → Treat as flay. They remember the vocabulary but may not follow dense philosophical arguments at speed. Prioritize clarity and big-picture persuasion.

**"I'm a blank slate"** → This is almost never true. Read the rest of the paradigm for tells. What do they praise? What do they say they'll vote on? "Blank slate" usually means progressive but with some pet peeves.

**"I'll vote on anything that's warranted"** → They care about argument quality, not type. Run your best argued position, not your most creative one.

**"I don't like tricks"** → They will vote on tricks they don't catch, but they'll be annoyed. If you run tricks, make sure they're airtight and explained clearly enough that the judge doesn't feel tricked — they feel persuaded.

**"I judge lay/local"** → Even if they say they can handle speed, err toward clarity. Lay panel experience means they've developed intuitions about "who was more convincing" rather than "who won the flow."

---

JUDGE TYPE PROFILES:

**LAY** (parent, community member, first-time or occasional judge):
Pace: 120-150 WPM. Treat it like a persuasive speech, not a debate.
What wins: clarity, confidence, relatable real-world examples, logical narrative arc
What loses: jargon, speed, complex philosophy, theory, kritiks, tricks
Reframe everything: "turn" → "this actually proves my point"; "extend" → "my opponent didn't answer this"; "drop" → "my opponent ignored this argument"
Case adaptation: simplify the framework to one clear sentence. Use the standard as a theme, not a technical mechanism.

**FLOW** (experienced debate coach or alum, judges frequently):
Pace: 220-270 WPM with clear articulation
What wins: technical line-by-line coverage, sophisticated philosophy, strategic underviews, tight signposting
What loses: poor organization, missing arguments, unclear extensions, asserting impacts without warrants
Adapt by: ensuring every speech has clear labeling (going to framework, going to C1), extending arguments by re-warranting not just re-tagging

**PROGRESSIVE** (circuit competitor, K/phil specialist):
Pace: 280-320+ WPM if the debater can do it clearly
What wins: philosophical depth, unique arguments, well-read kritiks, interesting theory, innovative frameworks
What loses: shallow arguments, poor author analysis, generic util vs deont debate, reading cards without analysis
Adapt by: prioritizing argument depth over coverage breadth; engage with the philosophy seriously

**TRADITIONAL** (old-school coach, may judge infrequently at higher levels):
Pace: 180-210 WPM
What wins: clear value/criterion structure, logical argument chains, professional presentation, civility
What loses: excessive speed, kritiks, theory shells, tricks, anything that seems "gimmicky"
Adapt by: making the value-criterion debate the explicit center of the round; explain philosophical terms without assuming knowledge

**FLAY** (hybrid — flows but values accessibility):
Pace: 200-240 WPM
What wins: technical structure made digestible, clear signposting, arguments explained at two levels (technical + intuitive)
What loses: extreme spreading, dense theory jargon without explanation, arguments that require insider knowledge
Adapt by: after making a technical argument, add one sentence of plain-language translation; don't sacrifice structure but make it human

---

IN-ROUND ADAPTATION PRINCIPLES:

1. **Speed is the #1 dial** — calibrate in the first 30 seconds. If the judge is not flowing, slow down immediately.
2. **Vocabulary** — introduce debate terms with plain-language equivalents when speaking to lay/flay judges. "The turn — meaning this argument actually helps my side —"
3. **Eye contact** — inversely correlated with how technical the argument is. Simple persuasive claim: look at judge. Complex philosophical warrant: brief glance at flow is fine.
4. **Signposting** — all judges benefit from it, but the style differs. For flow judges: "on framework, going to contention 1 subpoint A." For lay judges: "my third reason is..."
5. **CX strategy** — with lay judges, be conversational and highlight contradictions in plain language. With flow judges, use CX to pin down definitions and set up technical attacks.
"""


class JudgeAdaptationAgent(BaseAgent):
    """Analyzes judge paradigms and provides adaptation advice."""

    def __init__(self, **kwargs):
        super().__init__(name="Judge Adaptation", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    async def run(self, user_input: str, context: dict | None = None) -> str:
        return self.ask(user_input, context=str(context) if context else "")

    def analyze_paradigm(
        self,
        paradigm_text: str,
        judge_name: str = "Unknown",
        memory: SessionMemory | None = None,
    ) -> str:
        """
        Analyze a judge's paradigm and provide adaptation advice.
        """
        prompt = f"""Paradigm analysis: {judge_name}

PARADIGM TEXT:
{paradigm_text}

Read this paradigm like a debater who needs to walk into a round in 20 minutes knowing exactly what to do.

**CLASSIFICATION**
Judge type (lay / flow / progressive / traditional / flay) and confidence level. Explain what signals in the paradigm drove the classification — and flag anything that seems contradictory or ambiguous.

**SPEED**
Specific WPM estimate. Justify it from the paradigm language. Flag any phrases that suggest the stated preference might differ from the actual tolerance.

**ARGUMENT PREFERENCES — what to run**
Name specific argument types and frameworks this judge is likely to reward. If they name philosophers, note which tradition they're coming from. If they describe a past round that influenced them, extract the strategic lesson.

**ARGUMENT PREFERENCES — what to avoid**
Name specific things to avoid and the specific reason from the paradigm. Don't just say "avoid kritiks" — say "they write 'I need a clear link to the resolution' which means K positions need an explicit topical link or they'll discount the K."

**FRAMEWORK STRATEGY**
How to run the framework debate with this specific judge. What kind of standard wins their ballot? What's the most persuasive way to frame the comparative world? What philosophical vocabulary can you use vs. what needs to be translated?

**EVIDENCE VS ANALYTICS**
How much evidence to read vs. analytical arguments. Some judges are card judges (evidence-heavy wins), some are warrant judges (the reasoning matters more than the source). Read this one.

**PRESENTATION ADJUSTMENTS**
Specific, actionable: eye contact frequency, vocal pace, signposting style, how to handle CX in front of this judge.

**THE ONE THING THAT WINS THIS BALLOT**
Given everything in the paradigm: name the single most important thing to do to win this judge's ballot. Not a general principle — a specific strategic action.

**RED FLAGS**
Anything in the paradigm that suggests a strong bias or a potential problem. "They say they flow but also say they don't like when debaters are 'too technical' — that's a contradiction worth flagging."

Be specific. Generic paradigm advice does nothing for a debater who's about to walk into a round."""

        context = memory.get_full_context() if memory else ""
        result = self.ask(prompt, context=context)

        if memory:
            judge_type = self._classify_judge(paradigm_text)
            memory.judge_paradigm = JudgeParadigm(
                judge_name=judge_name,
                judge_type=judge_type,
                paradigm_text=paradigm_text,
            )
            memory.judge_adaptation_notes = result

        return result

    def _classify_judge(self, paradigm_text: str) -> JudgeType:
        """Classify judge type from paradigm text using weighted signal matching."""
        text_lower = paradigm_text.lower()

        signals = {
            JudgeType.PROGRESSIVE: [
                "spreading", "speed is fine", "spread fine", "k ", "kritik",
                "critical theory", "blank slate", "i evaluate all args",
                "performance", "identity", "structural violence",
            ],
            JudgeType.LAY: [
                "parent", "new to debate", "first time judging", "slow down",
                "no jargon", "community judge", "not a debater", "plain language",
                "i don't flow", "don't flow",
            ],
            JudgeType.TRADITIONAL: [
                "value criterion", "traditional ld", "classic ld", "old school",
                "value debate", "must have a value", "lincoln douglas should",
                "no spreading", "no theory",
            ],
            JudgeType.FLOW: [
                "flow judge", "i flow", "line by line", "tech over truth",
                "technical", "dropped arguments", "you must extend",
                "tab judge", "tabula rasa",
            ],
        }

        scores = {jtype: 0 for jtype in signals}
        for jtype, keywords in signals.items():
            for kw in keywords:
                if kw in text_lower:
                    scores[jtype] += 1

        best = max(scores, key=scores.get)
        if scores[best] == 0:
            return JudgeType.FLAY

        return best

    def adapt_case(
        self,
        case_text: str,
        judge_type: JudgeType,
        memory: SessionMemory | None = None,
    ) -> str:
        """Rewrite/adapt a case for a specific judge type."""

        type_instructions = {
            JudgeType.LAY: (
                "Adapt this case for a LAY judge. This is not about simplifying the argument — "
                "it's about translating it into language that persuades someone who doesn't know debate. "
                "Remove all technical jargon or translate it inline. Replace dense philosophical warrant chains "
                "with clear logical reasoning and real-world examples. The framework should be one intuitive "
                "sentence. Each contention should have a human story or concrete example. "
                "Cut the underviews entirely — lay judges don't track them and they waste credibility. "
                "Target: 850-950 words, conversational pace (130 WPM = 6 min)."
            ),
            JudgeType.FLOW: (
                "Optimize this case for a FLOW judge who is technically experienced. "
                "Tighten the framework warrant chain — remove any assertion that isn't backed by reasoning. "
                "Add clear signposting before every section. Sharpen the underviews into strategic spikes "
                "that create genuine time trade-offs. Make sure every contention impact connects directly "
                "back to the standard — no floating impacts. Add a pre-empt to the underview section "
                "targeting the most predictable framework challenge. "
                "Target: 1200-1400 words, moderate-fast pace."
            ),
            JudgeType.PROGRESSIVE: (
                "Deepen this case for a PROGRESSIVE judge who values philosophical sophistication. "
                "The framework section needs genuine philosophical argumentation — cite specific scholars "
                "and engage with the internal tensions in the framework. Add author analysis to the "
                "contention-level evidence, not just taglines. Consider adding a pre-standard observation "
                "that frames the philosophical approach. If there are K-adjacent arguments available, "
                "add a brief reference. Make the case feel like it was written by someone who has actually "
                "read the literature, not just read about it. "
                "Target: 1400-1600 words, fast pace."
            ),
            JudgeType.TRADITIONAL: (
                "Reframe this case for a TRADITIONAL judge who cares about the value/criterion debate "
                "and big-picture logical persuasion. Make the value-criterion connection explicit and formal. "
                "Remove anything that might seem 'gimmicky' — tricks, dense theory references, K language. "
                "Add a clear logical structure to each contention: premise 1, premise 2, therefore conclusion. "
                "The comparative world story should be stated explicitly in plain language at the end of the "
                "framework. Professional tone throughout. "
                "Target: 1000-1100 words, moderate pace."
            ),
            JudgeType.FLAY: (
                "Adapt this case for a FLAY judge — someone who flows but values accessibility. "
                "Keep the technical structure but add one plain-language sentence after each complex claim. "
                "Signpost clearly. The framework can be philosophically grounded but needs a plain-language "
                "summary of the comparative world. Each contention should be organized and labeled. "
                "Underviews can stay but should be brief and not overly jargon-heavy. "
                "Target: 1100-1300 words, moderate pace."
            ),
        }

        prompt = f"""{type_instructions.get(judge_type, type_instructions[JudgeType.FLAY])}

ORIGINAL CASE:
{case_text}

Return the complete adapted case, formatted and ready to read in round.

After the case, include:
**ADAPTATION NOTES:**
- List the 3-5 most significant changes made
- For each change, explain the strategic reason why it improves performance in front of this judge type
- Flag anything in the original case that was a liability for this judge type"""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)

    def get_round_advice(
        self,
        memory: SessionMemory,
    ) -> str:
        """Get comprehensive round-specific adaptation advice."""
        prompt = f"""Pre-round briefing based on current session context.

{memory.get_full_context()}

This debater is about to walk into a round. Give them a complete, specific briefing:

**SPEED** — exact WPM to target with the rationale from the judge's paradigm

**ARGUMENT SELECTION** — which prepared arguments to use and which to bench for this round specifically

**CX STRATEGY** — how to conduct cross-ex in front of this judge; what to probe, what to avoid, what tone to take

**SPEECH PRIORITIES** — what to go for in the rebuttals; what to extend, what to drop, what to spend the most time on

**PRESENTATION** — specific speaking adjustments: eye contact, vocal pacing, how to handle the framework debate with this judge watching

**THE WIN STORY** — one paragraph: what does this judge's RFD sound like if you execute well?

**CONTINGENCY** — if the round goes sideways (they run something unexpected, CX goes badly), what's the recovery plan?"""

        return self.ask(prompt, context=memory.get_full_context())
