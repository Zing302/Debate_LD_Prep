"""
Instruction Data Generator — Creates fine-tuning prompt/completion pairs from collected debate data.

Transforms raw cases, rounds, and evidence into structured instruction-tuning examples
covering: case analysis, rebuttal generation, CX prep, judge adaptation, and opponent scouting.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Optional

from rich.console import Console

from data_pipeline.schema import (
    Case, Card, Round, TeamRecord, JudgeParadigm, InstructionPair,
    Side, DebateStyle, JudgeType,
)

console = Console()


# ─── Instruction Templates ───────────────────────────────────────────────────

CASE_ANALYSIS_TEMPLATES = [
    "Analyze this {side} case on the topic: \"{topic}\". Identify its strengths, weaknesses, and the best arguments against it.",
    "What are the key vulnerabilities in this {side} case? How would you attack it in a rebuttal?",
    "Break down the framework in this {side} case. Is the value/criterion pairing strategic? What alternatives exist?",
    "If you were debating against this {side} case, what would your top 5 responses be?",
    "Evaluate this {side} case for a {judge_type} judge. Would this case be effective? Why or why not?",
]

REBUTTAL_TEMPLATES = [
    "Write a {speech} responding to these arguments:\n\n{arguments}\n\nPrioritize strategically for a {time_limit} speech.",
    "I'm {side} and my opponent just ran these arguments. Write a line-by-line response for each:\n\n{arguments}",
    "Generate a {speech} that addresses the opponent's framework, both contentions, and extends my {side} case.",
]

CX_TEMPLATES = [
    "Generate {num_questions} strategic cross-examination questions for this {opp_side} case:\n\n{case_text}",
    "I'm about to cross-examine someone running this {opp_side} case. Give me questions that set up my {side} arguments.",
    "What are the best concession-seeking CX questions against a {style} {opp_side} case on this topic?",
]

JUDGE_ADAPTATION_TEMPLATES = [
    "How should I adapt my {side} case for a {judge_type} judge? What should I change about speed, vocabulary, and argument selection?",
    "Rewrite this case for a {judge_type} judge:\n\n{case_text}",
    "My judge has this paradigm:\n\n{paradigm}\n\nWhat type of judge is this, and how should I adapt my {style} {side} case?",
]

BLOCKS_TEMPLATES = [
    "Write answers (blocks) to these arguments:\n\n{arguments}\n\nProvide 4 responses per argument with at least one evidence-based answer.",
    "Generate an A2 (answer to) block for: {argument}\n\nInclude analytical and evidence-based responses.",
]

STRATEGY_TEMPLATES = [
    "Based on this opponent's disclosure record, what will they likely run and how should I prepare?\n\n{disclosure}",
    "What is the best {side} strategy on this resolution for a {judge_type} judge?\n\nResolution: \"{topic}\"",
    "I'm hitting an opponent who runs {opponent_style}. I debate {my_style}. What's my game plan?",
]


class InstructionGenerator:
    """Generates instruction-tuning examples from debate data."""

    def __init__(self):
        self.pairs: list[InstructionPair] = []
        self.stats = {
            "case_analysis": 0,
            "rebuttal": 0,
            "cross_ex": 0,
            "judge_adaptation": 0,
            "blocks": 0,
            "strategy": 0,
        }

    def generate_from_case(self, case: Case) -> list[InstructionPair]:
        """Generate instruction pairs from a single case."""
        generated = []
        side = case.side.value
        topic = case.topic or "current topic"
        case_text = case.full_text[:2000] if case.full_text else str(case)

        # ── Case Analysis instructions ──
        for template in random.sample(CASE_ANALYSIS_TEMPLATES, min(2, len(CASE_ANALYSIS_TEMPLATES))):
            judge_type = random.choice(["lay", "flow", "progressive", "traditional"])
            instruction = template.format(
                side=side, topic=topic, judge_type=judge_type,
            )
            generated.append(InstructionPair(
                instruction=instruction,
                input_context=case_text,
                response="",  # To be filled by teacher model or human
                category="case_analysis",
                topic=topic,
            ))
            self.stats["case_analysis"] += 1

        # ── CX prep instructions ──
        opp_side = "Neg" if case.side == Side.AFF else "Aff"
        for template in random.sample(CX_TEMPLATES, 1):
            instruction = template.format(
                opp_side=opp_side, side=side,
                case_text=case_text[:1500],
                num_questions=random.choice([5, 8, 10]),
                style=case.style.value if case.style else "philosophy",
            )
            generated.append(InstructionPair(
                instruction=instruction,
                input_context=case_text,
                response="",
                category="cross_ex",
                topic=topic,
            ))
            self.stats["cross_ex"] += 1

        # ── Judge adaptation instructions ──
        for jt in random.sample(list(JudgeType), 2):
            template = random.choice(JUDGE_ADAPTATION_TEMPLATES[:2])
            instruction = template.format(
                side=side, judge_type=jt.value,
                case_text=case_text[:1500],
                style=case.style.value if case.style else "philosophy",
                paradigm="",
            )
            generated.append(InstructionPair(
                instruction=instruction,
                input_context=case_text if "case_text" not in template else "",
                response="",
                category="judge_adaptation",
                topic=topic,
            ))
            self.stats["judge_adaptation"] += 1

        self.pairs.extend(generated)
        return generated

    def generate_from_rounds(
        self, team_record: TeamRecord
    ) -> list[InstructionPair]:
        """Generate instruction pairs from a team's round history."""
        generated = []

        if len(team_record.rounds) < 3:
            return generated

        # ── Strategy / scouting instructions ──
        disclosure_summary = self._summarize_disclosure(team_record)

        for template in random.sample(STRATEGY_TEMPLATES[:1], 1):
            instruction = template.format(
                disclosure=disclosure_summary,
                side=random.choice(["Aff", "Neg"]),
                judge_type=random.choice(["lay", "flow", "progressive"]),
                topic="current topic",
                opponent_style="phil",
                my_style="LARP",
            )
            generated.append(InstructionPair(
                instruction=instruction,
                input_context=disclosure_summary,
                response="",
                category="strategy",
                topic="",
            ))
            self.stats["strategy"] += 1

        self.pairs.extend(generated)
        return generated

    def _summarize_disclosure(self, record: TeamRecord) -> str:
        """Create a text summary of a team's disclosure for training data."""
        lines = [
            f"Debater: {record.debater_name} ({record.school})",
            f"Total rounds disclosed: {len(record.rounds)}",
            "",
        ]
        for r in record.rounds[:10]:
            lines.append(
                f"- {r.tournament} {r.round_name}: {r.side.value} "
                f"vs {r.opponent or 'Unknown'} "
                f"(Judge: {r.judge or 'Unknown'})"
            )
        return "\n".join(lines)

    def generate_synthetic_pairs(
        self,
        topics: list[str],
        num_per_topic: int = 20,
    ) -> list[InstructionPair]:
        """
        Generate synthetic instruction pairs for topics.

        These pairs have empty responses — they need to be filled
        by a teacher model (GPT-4/Claude) or human expert.
        """
        generated = []

        for topic in topics:
            for _ in range(num_per_topic):
                category = random.choice([
                    "case_analysis", "rebuttal", "cross_ex",
                    "judge_adaptation", "blocks", "strategy",
                ])
                side = random.choice(["Aff", "Neg"])
                judge = random.choice(["lay", "flow", "progressive", "traditional"])
                style = random.choice(["philosophy", "LARP", "tricks", "K"])

                if category == "case_analysis":
                    instruction = random.choice(CASE_ANALYSIS_TEMPLATES).format(
                        side=side, topic=topic, judge_type=judge,
                    )
                elif category == "rebuttal":
                    instruction = f"Write a {'1AR' if side == 'Aff' else '2NR'} on the topic: \"{topic}\". Assume typical {style} arguments from the opponent."
                elif category == "cross_ex":
                    instruction = f"Generate 8 strategic CX questions for a {style} {'Neg' if side == 'Aff' else 'Aff'} case on: \"{topic}\""
                elif category == "judge_adaptation":
                    instruction = f"How should I adapt a {style} {side} case on \"{topic}\" for a {judge} judge?"
                elif category == "blocks":
                    instruction = f"Write response blocks for common {side} arguments on: \"{topic}\". Include answers to framework, solvency, and impact arguments."
                else:
                    instruction = f"What's the best {side} strategy on \"{topic}\" for a {judge} judge pool at a national circuit tournament?"

                generated.append(InstructionPair(
                    instruction=instruction,
                    input_context="",
                    response="",  # To be filled
                    category=category,
                    difficulty=random.choice(["intermediate", "advanced", "toc_level"]),
                    topic=topic,
                ))
                self.stats[category] = self.stats.get(category, 0) + 1

        self.pairs.extend(generated)
        return generated

    def save(self, output_path: Path | str):
        """Save all generated instruction pairs as JSONL."""
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)

        with open(output, "w") as f:
            for pair in self.pairs:
                f.write(pair.model_dump_json() + "\n")

        console.print(
            f"[green]✓ Saved {len(self.pairs)} instruction pairs to {output}[/green]"
        )
        self._print_stats()

    def _print_stats(self):
        console.print("\n[cyan]Generation Stats:[/cyan]")
        for cat, count in sorted(self.stats.items()):
            console.print(f"  {cat}: {count}")


# ─── CLI ──────────────────────────────────────────────────────────────────────

def main():
    console.print(
        "\n[bold magenta]═══ LD Debate AI — Instruction Generator ═══[/bold magenta]\n"
    )

    gen = InstructionGenerator()

    # Generate synthetic pairs for sample topics
    sample_topics = [
        "Resolved: In the United States, the principle of governmentaleli legitimacy ought to supersede national security interests.",
        "Resolved: A just government ought to prioritize environmental protection over economic growth.",
        "Resolved: The United States ought to eliminate its nuclear arsenal.",
    ]

    gen.generate_synthetic_pairs(sample_topics, num_per_topic=30)
    gen.save("./data/training/instruction_pairs.jsonl")

    console.print(f"\n[green]Done! Generated {len(gen.pairs)} training examples.[/green]")


if __name__ == "__main__":
    main()
