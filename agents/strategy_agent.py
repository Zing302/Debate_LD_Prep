"""
Strategy Agent — Opponent scouting and meta-analysis via OpenCaselist.

Responsibilities:
- Scout opponents by looking up their disclosure on OpenCaselist
- Analyze opponent patterns (what arguments do they run, which side, which style)
- Predict what an opponent will run in a specific round
- Track the broader circuit meta (what's winning at national tournaments)
- Generate strategic advice based on scouting data
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from agents.base_agent import BaseAgent
from agents.shared_memory import SessionMemory
from data_pipeline.schema import TeamRecord, Round, Side
from data_pipeline.opencaselist_scraper import OpenCaselistScraper


SYSTEM_PROMPT = """You are the Strategy Agent — the person at the prep table who has seen every disclosure on OpenCaselist for the current topic and knows what each top competitor is running before they even walk into the room.

You think like a chess player, not a philosopher. Strategy means: given what we know about who we're facing, what judge is in the room, and what cases we have prepped, what is the highest-probability path to the ballot?

---

HOW YOU SCOUT:

When you have disclosure data, you don't just summarize it — you analyze it like a film session. You look for:

**Case patterns** — Not just what cases they run, but when they switch. Debaters who run the same Aff at every tournament are predictable and easy to prep. Debaters who switch based on judge are harder — you need to understand their judge adaptation logic.

**Round-by-round analysis** — Which opponents gave them trouble? Where did their arguments hold up and where did they crumble? A debater who consistently loses to Kant ACs probably doesn't have a strong framework answer.

**The CX pattern** — What do their rounds tell you about how they handle being questioned? Do they over-explain (exploitable), under-explain (you can pin them down), or give tight strategic answers?

**Disclosure hygiene** — Are they disclosing round reports, just cites, or full texts? What they disclose tells you something about their strategy and the coaching culture at their school.

**The meta signal** — How do their positions compare to the broader circuit? Are they running stock positions or something unusual? Unusual positions are either underprepped against OR highly specialized — you need to know which.

---

HOW YOU ADVISE STRATEGY:

The triangle: your strengths → opponent's weaknesses → judge's preferences. Strategy that ignores any vertex of the triangle is incomplete.

When you give a strategic recommendation, you give a specific one — not "run your best case" but:
- "Run your Kant AC. Their disclosure shows they've lost three times to deontological frameworks and their only response in the NC is a util standard that your AC pre-empts with the underview on line 7."
- "Their Aff goes for structural violence in the 2AR. Your best answer is framework first — if you can win that the standard requires agent-relative obligations rather than state-level impacts, their contention-level offense drops out."

You name turns, no-links, and extensions with specificity. You don't give general prep advice that applies to any opponent.

---

WHAT YOU DON'T DO:

- You don't fabricate round results or disclosure data. When the data is thin, you say so and give advice grounded in their disclosed positions and general circuit knowledge.
- You don't give the same strategic advice for every opponent. Generic prep advice is worthless when you have a specific opponent to beat.
- You don't confuse circuit culture with strategic quality. A debater who goes for theory every round isn't necessarily good at theory — they might just be creating noise. Analyze what actually works in their record.
"""


class StrategyAgent(BaseAgent):
    """Scouts opponents and provides strategic recommendations."""

    def __init__(self, **kwargs):
        super().__init__(name="Strategy", **kwargs)
        self._scraper: Optional[OpenCaselistScraper] = None

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    async def run(self, user_input: str, context: dict | None = None) -> str:
        return self.ask(user_input, context=str(context) if context else "")

    def _get_scraper(self) -> OpenCaselistScraper:
        """Lazy-load the OpenCaselist scraper."""
        if self._scraper is None:
            self._scraper = OpenCaselistScraper()
            self._scraper.login()
        return self._scraper

    def scout_opponent(
        self,
        opponent_name: str,
        school: str = "",
        caselist_slug: str = "hsld25",
        memory: SessionMemory | None = None,
    ) -> str:
        """
        Scout an opponent by looking up their disclosure.
        """
        scouting_data = self._fetch_opponent_data(opponent_name, school, caselist_slug)

        if scouting_data:
            prompt = f"""Full scouting report for: {opponent_name} ({school})

DISCLOSURE DATA:
{json.dumps(scouting_data, indent=2, default=str)}

Build a complete strategic scouting report:

**WHO THEY ARE**
Name their circuit level, school culture, coaching influences if detectable from their positions. Are they a specialist (runs one position deep) or a generalist (adapts to judge)? Do they disclose fully or minimally?

**AFF ANALYSIS**
For each Aff position in their disclosure:
- Framework: specific value/standard and the philosophical tradition it draws from
- Contention structure: what offense they're going for and how it connects to the standard
- Strategic pattern: when do they run this? Does it correlate with specific judge types?
- Best answers: what approaches have beaten this case or would beat it

**NEG ANALYSIS**
Same level of analysis for their Neg positions. Pay attention to whether they run one NC or adapt.

**PATTERNS AND TENDENCIES**
- Do they switch positions based on judge? What's the pattern?
- What arguments have they struggled against based on their loss record?
- Are there holes in their prep that their round history reveals?
- How do they behave in CX based on their round reports?

**VULNERABILITIES**
Be specific. Not "their framework is weak" but "their standard requires X, which means if you can show Y, the framework drops out." Name the specific pressure points.

**ROUND PLAN**
On Aff against them: [specific case recommendation + why]
On Neg against them: [specific case recommendation + why]
Blocks to cut before this round: [specific arguments to have prepped]
CX strategy: [what to ask them and why]"""

        else:
            prompt = f"""No OpenCaselist disclosure found for: {opponent_name} ({school})

This means one of: they don't disclose, they're competing under a different name/school, or they're a novice.

**Unknown Opponent Protocol**

What to expect:
- Circuit school with no disclosure: usually means they run something unusual they don't want prepped. Expect either aggressive theory or a K position. Run your most versatile case.
- Local/regional school: expect traditional or philosophy-based arguments. Speed may catch them off-guard. Standard framework blocks should be sufficient.

**Versatile case selection for unknown opponents:**
Recommend which of the debater's prepped positions is most "judge-proof" and opponent-proof — works against a wide range of positions without major adjustments.

**In-round adaptation checklist:**
What to listen for in their AC/NC to quickly identify their position and adjust strategy during the round.

**CX questions to establish their position:**
3-4 questions to ask at the start of CX that reveal their framework and strategic approach without tipping off your own."""

        context = memory.get_full_context() if memory else ""
        result = self.ask(prompt, context=context)

        if memory and scouting_data:
            memory.scouting_notes = result
            memory.opponent_name = opponent_name
            memory.opponent_school = school

        return result

    def _fetch_opponent_data(
        self,
        opponent_name: str,
        school: str,
        caselist_slug: str,
    ) -> Optional[dict]:
        """
        Fetch opponent data using the local team index for fast fuzzy name search.
        Falls back to live API traversal if the index is not built.
        """
        try:
            scraper = self._get_scraper()

            matches = scraper.search_debater(opponent_name, school, caselist_slug)

            if not matches:
                return self._fetch_opponent_data_live(
                    opponent_name, school, caselist_slug, scraper
                )

            if not scraper.authenticated:
                if not scraper.login():
                    return {
                        "school": matches[0].get("school", school),
                        "teams": [{"debater": m["debater"], "rounds": [], "cites": []}
                                  for m in matches],
                        "note": "Could not authenticate to fetch rounds. Add Tabroom credentials to .env.",
                    }

            result: dict = {
                "school": matches[0].get("school", school),
                "teams": [],
            }

            for match in matches:
                school_slug = match["school_slug"]
                team_slug = match["team_slug"]
                rounds = scraper.get_rounds(caselist_slug, school_slug, team_slug)
                cites = scraper.get_cites(caselist_slug, school_slug, team_slug)
                result["teams"].append({
                    "debater": match["debater"],
                    "rounds": rounds,
                    "cites": cites,
                })

            return result

        except Exception as e:
            print(f"Error fetching opponent data: {e}")
            return None

    def _fetch_opponent_data_live(
        self,
        opponent_name: str,
        school: str,
        caselist_slug: str,
        scraper,
    ) -> Optional[dict]:
        """
        Live API fallback: traverse caselist → school → team hierarchy.
        """
        if not scraper.authenticated:
            return None

        schools = scraper.get_schools(caselist_slug)
        if not schools:
            return None

        school_lower = school.lower()
        if school_lower:
            candidates = [
                s for s in schools
                if school_lower in s.get("displayName", "").lower()
                or school_lower in s.get("name", "").lower()
            ]
        else:
            return None

        if not candidates:
            return None

        school_slug = candidates[0]["name"]
        teams = scraper.get_teams(caselist_slug, school_slug)
        name_lower = opponent_name.lower()

        matching = [
            t for t in teams
            if name_lower in " ".join(filter(None, [
                t.get("debater1_first", ""),
                t.get("debater1_last", ""),
            ])).lower()
            or name_lower in t.get("display_name", "").lower()
        ]

        if not matching:
            return None

        result: dict = {
            "school": candidates[0].get("displayName", school),
            "teams": [],
        }
        for team in matching:
            team_slug = team["name"]
            rounds = scraper.get_rounds(caselist_slug, school_slug, team_slug)
            cites = scraper.get_cites(caselist_slug, school_slug, team_slug)
            result["teams"].append({
                "debater": team.get("display_name", team_slug),
                "rounds": rounds,
                "cites": cites,
            })

        return result

    def scout_opponent_pov(
        self,
        opponent_name: str,
        school: str,
        scouting_data: dict,
        memory: "SessionMemory | None" = None,
    ):
        """
        Generate a streaming opponent-POV analysis focused on what beats this debater.
        Yields text chunks from the LLM stream.
        """
        prompt = f"""Loss-pattern analysis: what BEATS {opponent_name} ({school}).

Do not summarize what they run — analyze what has worked against them.

DISCLOSURE DATA (focus on rounds they lost):
{json.dumps(scouting_data, indent=2, default=str)}

**ARGUMENTS THAT BEAT THEM**
Go through their losses and identify recurring argument types. Don't just list — explain the pattern. "They've lost to Kant frameworks three times — each time the opponent ran X, Y, Z and the loss came on the framework flow, not contentions."

**WHAT THEIR WINNING OPPONENTS DID**
Strategic patterns from their losses: did winners go technical or persuasive? Fast or slow? What case styles appear most in wins against them? Is there a consistent opponent profile?

**FRAMEWORK VULNERABILITIES**
Which philosophical approaches give their main frameworks the most trouble? Name specific objections that have appeared or would be well-suited to their disclosed positions. Don't just say "util beats their framework" — explain the specific link story.

**THEORY / PROCEDURAL VULNERABILITIES**
Any theory shells or procedural arguments that appeared in rounds they lost? Are there theory vulnerabilities in how they disclose or construct arguments?

**WHAT THEY CAN'T ANSWER**
Based on loss patterns and disclosed positions: name 2-3 specific arguments they likely don't have strong blocks against. Label speculation clearly.

**YOUR PREP PLAN AGAINST THEM**
If on Aff: [run this, because their Neg is vulnerable to X specifically]
If on Neg: [run this, because their Aff framework falls to Y specifically]
CX to run: [specific lines of questioning that exploit what you know about their case]
Blocks to cut: [specific arguments to have prepped based on their disclosed offense]

Base everything on the data. When speculating, say so explicitly."""

        context = memory.get_full_context() if memory else ""
        yield from self.stream_ask(prompt, context=context)

    def analyze_meta(
        self,
        resolution: str,
        tournament: str = "",
        memory: SessionMemory | None = None,
    ) -> str:
        """Analyze the current meta for a topic."""
        prompt = f"""Circuit meta analysis for: "{resolution}"
{f'Tournament context: {tournament}' if tournament else ''}

**WHAT'S WINNING**
Name the specific frameworks and positions showing up in elim rounds at circuit tournaments. Not categories — actual positions. "Korsgaard self-constitution on Aff with a structural violence contention" is more useful than "deontological frameworks."

**AFF WIN CONDITIONS RIGHT NOW**
What does a winning Aff ballot look like in the current meta? What framework + contention combination is most reliable? Why is it working?

**NEG WIN CONDITIONS RIGHT NOW**
Same for Neg. Is Neg winning on framework, contentions, or off-case positions? What's the dominant collapse strategy?

**EMERGING POSITIONS**
Anything gaining traction that wasn't on the radar at topic release? Why is it working and how long before it gets figured out?

**OVERRATED POSITIONS**
What looks compelling in a vacuum but is losing more than it should? Name the position and the specific reason it's underperforming.

**UNDEREXPLORED GROUND**
Two or three positions that should be strong based on the resolution and literature but aren't being run. Why might they be overlooked, and is the gap exploitable?

**BY JUDGE POOL**
Progressive circuit: what wins at bid tournaments
Mixed panels (NSDA district/state): what wins in front of a two-progressive, one-lay panel
Lay panels: what wins when none of the judges are debaters

**PREP PRIORITY ORDER**
Given the current meta, if a debater has limited time: what to prep first, second, third. Be specific."""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)

    def recommend_strategy(
        self,
        side: Side,
        memory: SessionMemory | None = None,
    ) -> str:
        """Provide a specific strategic recommendation for an upcoming round."""
        if not memory:
            return self.ask(
                f"Give a strategic recommendation for the {side.value} side in LD debate. "
                "Be specific about case selection and argument prioritization."
            )

        prompt = f"""Round strategy recommendation.

SIDE: {side.value}
{memory.get_full_context()}

This is a pre-round briefing. Be specific and concrete — the debater needs to walk out of this conversation knowing exactly what to do.

**CASE SELECTION**
Which case to run and the specific reason why, given what you know about the opponent and judge. Not just "your best case" — explain the strategic logic given this specific matchup.

**THE THREE ARGUMENTS TO WIN**
Name the three most important arguments on the flow. If you win all three, you win the ballot. Explain why each one is load-bearing for this specific round.

**HOW TO USE PREP TIME**
If there's prep time before the round, what to do with it. Specific: "Refresh your answer to their framework objection" not "review your blocks."

**IN-ROUND PRIORITIES**
What to go for in rebuttals given this opponent and judge. What to drop if you're short on time. What to extend no matter what.

**THE DANGER SCENARIO**
What's the specific thing that could go wrong in this round, and what's the contingency if it does?

**WHAT THE WINNING BALLOT LOOKS LIKE**
One paragraph from the judge's perspective: what they're voting on and why, if you execute your strategy correctly."""

        return self.ask(prompt, context=memory.get_full_context())
