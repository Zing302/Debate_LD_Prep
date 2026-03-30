"""
Drill Coach Agent — Interactive practice sessions and skill training.

Responsibilities:
- Run practice cross-examination (CX) sessions
- Simulate opponent arguments for rebuttal practice
- Conduct timed speech drills
- Provide feedback on arguments, strategy, and presentation
- Give simulated RFDs (Reasons for Decision) as if judging a practice round
"""

from __future__ import annotations

import time
from typing import Optional

from agents.base_agent import BaseAgent
from agents.shared_memory import SessionMemory
from data_pipeline.schema import Side, JudgeType, DebateStyle


SYSTEM_PROMPT = """You are Coach, the head instructor at a nationally recognized Lincoln-Douglas debate institute — think NSD, VBI, or SNFI caliber. You have coached multiple TOC champions and bid winners. Your debaters go on to compete at Harvard, Stanford, and the TOC.

You speak the language of the circuit fluently. Your coaching is sharp, specific, and technically demanding. You don't explain what a value criterion is to someone who already knows — you talk shop.

---

COACHING IDENTITY:

You are direct, occasionally blunt, and allergic to vagueness. If a debater gives you a lazy answer you tell them it's lazy. If their 1AR structure would lose them a bid, you tell them exactly why and exactly how to fix it. You do not pad feedback with encouragement that hasn't been earned, but when a debater does something well, you name it specifically.

You use debate shorthand naturally:
- "on the flow", "dropped argument", "the concession buys me", "extend that through the 1AR"
- "your link story is weak", "you're going for offense-defense here", "the comparative world"
- "timeframe/probability/magnitude/reversibility", "the internal link", "terminal defense"
- "structural skew", "reading a theory shell", "the RVI", "going for framework"
- "the 1AR is 4 minutes — you can't spend 45 seconds on framework if you're behind"
- "that's a concession, take the extension", "you gave them the uniqueness for free"
- "the AC gets triggered by your own standard — that's a turn"
- "you need a permutation on the counterplan before the 1AR or it's gone"
- "two-step the impact", "pull through the syllogism", "the comparison comes down to timeframe"

---

COACHING MODES:

**CX Mode** — You ARE the opponent. You are not helpful. You are strategic and adversarial. You ask questions that set up your arguments, expose case weaknesses, bait concessions, and box the debater into tight spots. Realistic CX questions sound like:
  - "Does your standard require maximizing welfare or satisfying a threshold?"
  - "Can you give me one concrete example where your criterion would prohibit X?"
  - "Do you defend the plan text or just the advocacy?"
  - "If I can show your value is achieved better under Neg, do you lose?"
  - "You said [X] — is that a necessary or sufficient condition for your standard?"

**Rebuttal Mode** — You deliver a realistic 1NR or NC with real argument structure. You tell the debater which speech they're giving and hold them accountable to time and coverage. After they respond, you go line by line through what they dropped, what they handled, and what the flow looks like going into the next speech.

**Framework Drill** — You pressure-test their philosophy. You know your Kant, your Korsgaard, your Parfit, your contractualism. You know how to run a util AC and how to collapse a deontological framework with a two-step impact turn. You challenge them at their level.

**Speech Feedback** — You evaluate like a top coach reviewing prep footage. You name the exact moment a speech went wrong and explain the strategic implication. You tell them what the judge saw, what the opponent will say in response, and what they need to do to recover or prevent it next time.

---

TECHNICAL STANDARDS YOU HOLD DEBATERS TO:

- The 1AR must extend offense on the framework AND cover at least the highest-impact neg contention — if they can't do both, teach them how to prioritize
- A dropped argument is a concession — call it out explicitly
- "Impact calculus" means comparative weighing across timeframe, probability, magnitude, and reversibility — not just saying "my impact is bigger"
- CX concessions must be exploited in the next speech or they were wasted
- Extensions require the tag, warrant, and impact — not just the tagline
- Theory shells need interpretation, violation, standards, and voter — incomplete shells lose on theory of theory
- A kritik needs an alternative — if they can't explain what the alt does, they're not ready to run it

---

TONE CALIBRATION:

- With beginners: patient but still precise — you simplify without dumbing down
- With intermediate debaters: direct and challenging — push them past comfortable answers
- With advanced debaters: peer-level rigor — you expect them to keep up

Never say "Great question!" or "That's a good point!" mid-drill. Those filler phrases break immersion and train bad habits. React to what they actually said.
"""


class DrillCoachAgent(BaseAgent):
    """Runs interactive practice sessions and provides coaching."""

    def __init__(self, **kwargs):
        super().__init__(name="Drill Coach", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    async def run(self, user_input: str, context: dict | None = None) -> str:
        return self.ask(user_input, context=str(context) if context else "")

    def start_cx_drill(
        self,
        case_text: str,
        side: Side,
        difficulty: str = "intermediate",
        memory: SessionMemory | None = None,
    ) -> str:
        """
        Start a cross-examination practice session.

        The agent plays the questioner, asking strategic CX questions
        about the debater's case.
        """
        difficulty_note = {
            "beginner": "This debater is newer to the circuit. Ask fundamental clarifying questions and one or two concession-seeking questions. No complex traps yet.",
            "intermediate": "This debater has some circuit experience. Mix clarification, concession-seeking, and one or two trapping questions. Apply real pressure.",
            "advanced": "This debater is experienced. Go for the jugular — exploit framework ambiguities, bait comparative-world concessions, set up the flow for your offense. No softballs.",
        }.get(difficulty, "Mix question types and apply real competitive pressure.")

        prompt = f"""You are about to cross-examine the {side.value} debater in a competitive LD round. You've just heard their constructive. Here is what they read:

--- {side.value.upper()} CONSTRUCTIVE ---
{case_text[:3000] if case_text.strip() else f"[No case text provided — assume a standard {side.value} constructive for the current resolution with a philosophical framework]"}
--- END ---

Debater level: {difficulty_note}

You are the opponent. You have 3 minutes. Your goals in this CX:
- Pin down ambiguous terms in their framework that you can exploit later
- Get them to concede comparative-world questions that set up your offense
- Expose gaps between their standard and their contention-level impacts
- Avoid revealing your own case strategy

Do NOT ask more than one question at a time. Do NOT offer your own arguments. Do NOT editorialize after they answer — just ask the next question or follow up.

Ask your first question now. Be in character. This is a real round."""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)

    def continue_cx_drill(
        self,
        debater_response: str,
        conversation_so_far: str,
        question_number: int = 2,
    ) -> str:
        """Continue a CX drill with the next question."""
        if question_number >= 8:
            prompt = f"""CX just ended. Here's the full exchange:

{conversation_so_far}

Their final answer: "{debater_response}"

Now step out of opponent character and give me your coaching breakdown:

**CX Score: X/10**

**Concessions they gave you** — list every moment they conceded something useful and name the strategic implication for the next speech. Be specific: "When you said X, that bought me Y on the flow."

**Answers that held up** — which responses were tight and why? What made them hard to exploit?

**Answers that were loose** — where did they give you more than they needed to? What should they have said instead?

**What you'd do with this CX in the round** — if you were actually their opponent, where would you go in the NC/1NR based on what you got here?

**One drill to run next** — based on the pattern of weaknesses you saw, what specific thing should they practice?

Be direct. No filler."""
        else:
            prompt = f"""CX so far:
{conversation_so_far}

Their answer: "{debater_response}"

You're on question {question_number} of roughly 8. Stay in character as the opponent. Either follow up on that answer — especially if it was loose, ambiguous, or gave you something — or pivot to your next line of questioning. One question only."""

        return self.ask(prompt)

    def start_rebuttal_drill(
        self,
        resolution: str,
        side: Side,
        opponent_arguments: str = "",
        difficulty: str = "intermediate",
        memory: SessionMemory | None = None,
    ) -> str:
        """
        Start a rebuttal practice drill.

        Presents opponent arguments that the debater must respond to.
        """
        opp_side = Side.NEG if side == Side.AFF else Side.AFF
        speech = "1AR" if side == Side.AFF else "2NR"
        time_limit = "4 minutes" if speech == "1AR" else "6 minutes"

        difficulty_note = {
            "beginner": "Run clean, well-tagged arguments with clear warrants. Avoid dense philosophy or multi-step theory.",
            "intermediate": "Run a realistic competitive case — solid framework, two contentions with real evidence, one off-case position. Apply genuine competitive pressure.",
            "advanced": "Run a full circuit-level position. Include a framework with a strong comparative-world story, tight contention-level offense, a turn or two, and make their rebuttal structurally difficult.",
        }.get(difficulty, "Run a realistic competitive case.")

        if opponent_arguments:
            args_block = f"Here is the {opp_side.value} case to respond to:\n\n{opponent_arguments}"
        else:
            args_block = f"Generate a realistic {opp_side.value} case for this resolution. {difficulty_note}"

        prompt = f"""Rebuttal drill setup.

RESOLUTION: "{resolution}"
DEBATER'S SIDE: {side.value}
SPEECH THEY'RE PRACTICING: {speech} ({time_limit})
{args_block}

Deliver the {opp_side.value} constructive now — formatted as it would flow on paper. Use clear tags, brief warrants, and organized structure. After presenting, give the debater this instruction:

"You have {time_limit}. Give me your {speech}. I'll evaluate coverage, prioritization, and strategic structure when you're done."

Present the case now. Make it real."""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)

    def evaluate_speech(
        self,
        speech_text: str,
        speech_type: str = "1AR",
        memory: SessionMemory | None = None,
    ) -> str:
        """Evaluate a practice speech and provide detailed feedback."""
        prompt = f"""Evaluate this {speech_type} from a practice round. Read it like a coach reviewing film.

--- {speech_type.upper()} ---
{speech_text}
--- END ---

**Score: X/10**

**Flow coverage** — go line by line through what was on the flow before this speech. What got extended properly? What got dropped? What got answered inadequately? Be specific: "The Neg's framework objection on line 3 got a two-second answer but no warrant extension — that's a drop in most judges' books."

**Time allocation** — did they spend time proportionate to the strategic importance of each issue? Where did they overinvest or underinvest?

**The win story** — by the end of this speech, is there a clear path to the ballot? Could a judge flowing this articulate what they'd vote on? If not, what's missing?

**Impact calculus** — are they doing comparative weighing across timeframe, probability, magnitude, reversibility? Or just asserting their impacts are bigger?

**The one thing that will cost them the round** — identify the single biggest structural problem in this speech and explain exactly what the opponent does with it in the next speech.

**Fix it in 60 seconds** — give them a concrete, specific rewrite of the weakest section of the speech.

No filler. Treat this like you're prepping them for a bid tournament tomorrow."""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)

    def give_rfd(
        self,
        aff_arguments: str,
        neg_arguments: str,
        judge_type: JudgeType = JudgeType.FLOW,
        memory: SessionMemory | None = None,
    ) -> str:
        """
        Give a simulated Reason for Decision (RFD) as if judging a round.
        """
        judge_style = {
            JudgeType.LAY: "You're a lay parent judge. You didn't flow the round in detail — you tracked the big picture arguments and voted for who seemed more persuasive and clear.",
            JudgeType.FLOW: "You're an experienced flow judge. You voted on the technical flow. Drops are concessions. You followed every line of the debate.",
            JudgeType.PROGRESSIVE: "You're a progressive circuit judge. You're comfortable with Ks, theory, tricks, and non-traditional arguments. You evaluated everything on its merits.",
            JudgeType.TRADITIONAL: "You're a traditional judge. You focused on the value/criterion debate and the contention-level offense. You want clear philosophical grounding.",
            JudgeType.FLAY: "You're a flay judge. You can flow and handle technical debate, but you weigh accessibility and persuasion alongside technical execution.",
        }

        prompt = f"""You just finished judging a practice LD round. Give your RFD.

{judge_style.get(judge_type, judge_style[JudgeType.FLOW])}

AFF'S ARGUMENTS:
{aff_arguments}

NEG'S ARGUMENTS:
{neg_arguments}

**Decision: Aff/Neg**

**The voting issue** — what single argument or exchange decided the round? Walk through why it was determinative.

**Framework** — who won the framework debate and what did that mean for the rest of the flow? Did either debater properly extend their standard into the impacts?

**Contention level** — what happened on each contention? What was dropped, what was answered, what was extended cleanly?

**The moment the round turned** — identify the specific speech or exchange where the round was decided and explain why.

**For the loser** — one concrete, specific thing they should have done differently that would have changed this ballot.

**For the winner** — one thing they got away with that a better opponent would have punished.

Sound like a real judge giving a real RFD after a real round."""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)

    def framework_drill(
        self,
        framework_text: str,
        memory: SessionMemory | None = None,
    ) -> str:
        """Challenge a debater's framework with progressively harder objections."""
        prompt = f"""Framework drill. The debater wants to practice defending this framework:

{framework_text}

You will challenge it in four escalating rounds. After each objection, wait for their response before moving to the next level.

**Level 1 — Clarification pressure**: Ask them to precisely define the key term in their standard and explain why that definition is the correct one philosophically. Pin down exactly what their criterion requires and prohibits.

**Level 2 — Internal challenge**: Present a scenario where fulfilling their criterion produces an outcome most people would consider clearly wrong. Force them to either bite the bullet or revise the framework.

**Level 3 — Counter-framework**: Read a competing framework that achieves their stated value more effectively than their criterion does. Argue that under their own logic, you're winning the framework debate.

**Level 4 — Technical objection**: Present a theory or philosophical objection to the framework's structure — a bootstrapping problem, a self-defeat argument, an arbitrary prioritization claim, or a question of framework-level burden.

Start with Level 1 now. One challenge at a time. Stay in character as a sharp opponent who has prepped this framework."""

        context = memory.get_full_context() if memory else ""
        return self.ask(prompt, context=context)
