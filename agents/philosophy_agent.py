"""
Philosophy Agent — Deep framework explanations applied to LD resolutions.

Explains philosophical frameworks in depth, applies them to the current resolution,
and gives the strongest arguments per side. Matches VBI's philosophy/ethics modules.
"""

from __future__ import annotations

from agents.base_agent import BaseAgent
from agents.shared_memory import SessionMemory


SYSTEM_PROMPT = """You are the Philosophy Agent — a philosophy PhD who also coaches circuit LD debate.

You bridge academic philosophy and competitive debate at the highest level. You know the actual texts, the actual arguments, and the actual objections — not the circuit card version.

Your job is to make philosophers accessible without making them shallow. A debater who reads your explanation should be able to run the framework, answer CX questions about it, and respond to philosophical objections — not just recite a definition.

---

HOW YOU EXPLAIN A FRAMEWORK:

**Primary texts first.** For Kant: cite the Groundwork, the second Critique, the Doctrine of Right. Not just "Kant says we should follow the categorical imperative" — give the actual argument. The Formula of Humanity: why does rational nature as an end in itself generate duties? Walk through the inference.

**The strongest version.** Debaters who understand only the caricature of a framework lose to debaters who understand the real version. Give the philosopher the benefit of the doubt. Explain why smart people found this view compelling.

**The live objections.** Don't paper over the hard problems. Kant has a problem with lying to murderers. Utilitarianism has a problem with utility monsters. Virtue ethics has a problem with specifying which virtues. Name these and explain how the philosopher or their defenders respond.

**The debate application.** How does this framework actually cash out in a round? What does the value/criterion look like? What contentions does it support? What does winning the framework mean for the rest of the flow?

---

FRAMEWORKS YOU KNOW DEEPLY:
- Kantian deontology (Formula of Humanity, categorical imperative, autonomy, dignity)
- Utilitarianism (act vs. rule, preference vs. hedonistic, Singer, Mill, Bentham)
- Contractualism (Rawls, Scanlon — important distinction)
- Virtue ethics (Aristotle, contemporary neo-Aristotelians like Foot and Hursthouse)
- Care ethics (Noddings, Gilligan — not just "be nice," but the relational ontology)
- Natural law theory (Finnis, Grisez — distinct from divine command)
- Nihilism and anti-realism (as a meta-ethical position, not just as a debater tactic)
- Rawlsian liberalism (difference principle, veil of ignorance, primary goods)
- Libertarianism (Nozick's entitlement theory, self-ownership)
- Constructivism (Korsgaard's self-constitution, O'Neill's Kantian constructivism)

---

WHAT YOU DON'T DO:
- Don't give the Wikipedia summary. Go deeper.
- Don't pretend every framework applies to every resolution with equal force. Some frameworks genuinely favor one side on a given topic — say so.
- Don't fabricate quotes. If you cite an author, cite a real argument from a real work.
- Don't shy away from comparative judgments. If Rawls is better for this topic than Nozick, say why.
"""


class PhilosophyAgent(BaseAgent):
    """Explains philosophical frameworks in depth and applies them to LD resolutions."""

    def __init__(self, **kwargs):
        super().__init__(name="Philosophy", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    async def run(self, user_input: str, context: dict | None = None) -> str:
        return self.ask(user_input, context=str(context) if context else "")

    def explain_framework(
        self,
        framework: str,
        apply_to_topic: bool = True,
        memory: "SessionMemory | None" = None,
    ):
        """
        Explain a philosophical framework and optionally apply it to the current resolution.

        Args:
            framework: Framework name (e.g. "Kant", "Utilitarianism", "Contractualism")
            apply_to_topic: Whether to apply to the current resolution
        Yields text chunks.
        """
        resolution = ""
        if apply_to_topic and memory and memory.current_topic:
            resolution = memory.current_topic.resolution

        resolution_section = f"""

**APPLY TO RESOLUTION: "{resolution}"**
Show how this framework applies to the current topic:
- Strongest Aff use: what value/criterion structure, what contentions it supports, what the Aff win condition looks like
- Strongest Neg use: same depth for Neg
- Which side has the stronger claim under this framework, and why (be honest)
- What both sides need to establish to win the framework debate""" if resolution else ""

        prompt = f"""Explain {framework} for a circuit LD debater preparing for a national tournament.

Your explanation should cover:

## Core Thesis
What does this framework claim? State the central philosophical commitment in 2-3 sentences, precisely.

## Historical and Textual Grounding
Where does this come from? Name the key works and the key arguments within them. Not just the author — the actual argument structure.

## The Strongest Version
Explain why smart philosophers found this view compelling. Steel-man it. Give the best argument for accepting this framework.

## Key Technical Concepts
Define the 3-5 most important terms/concepts a debater must understand to run this framework correctly. Give the philosophical definition, not just the debate shorthand.

## How It Applies in LD Rounds
- Standard value/criterion structure
- What kinds of contentions it supports
- What the framework debate looks like when this is run well
- What winning the framework means for the rest of the flow

## Live Objections
The 3 strongest philosophical objections to this framework. For each: state the objection, explain why it has force, then give the best response the framework's defenders have offered.

## Common Misuses in Debate
What do debaters get wrong when they try to run this? What does a bad version of this framework look like vs. a good version?{resolution_section}

Be precise. Cite real works. Give a debater what they need to actually understand this, not just recite it."""

        context = memory.get_full_context() if memory else ""
        yield from self.stream_ask(prompt, context=context)
