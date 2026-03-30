"""
Pydantic data models for the LD Debate AI pipeline.

These schemas normalize all debate data into a consistent format
consumed by training data generators, agents, and fine-tuning scripts.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ─── Enums ───────────────────────────────────────────────────────────────────

class Side(str, Enum):
    AFF = "Aff"
    NEG = "Neg"


class JudgeType(str, Enum):
    LAY = "lay"
    FLOW = "flow"
    PROGRESSIVE = "progressive"
    TRADITIONAL = "traditional"
    FLAY = "flay"  # hybrid lay/flow


class DebateStyle(str, Enum):
    """The strategic orientation of a case."""
    PHIL = "philosophy"       # heavy framework / value debate
    LARP = "larp"             # policy-style plans, solvency, harms
    TRICKS = "tricks"         # a-priori arguments, spikes
    K = "kritik"              # critical theory
    THEORY = "theory"         # topicality, fairness/education shells
    TRADITIONAL = "traditional"  # classic LD: value, criterion, contentions


class CampSource(str, Enum):
    NSD = "NSD"
    SNFI = "SNFI"
    HARVARD = "Harvard"
    UTD = "UTD"
    VBI = "VBI"
    ISD = "ISD"
    OTHER = "Other"


# ─── Core Data Models ────────────────────────────────────────────────────────

class Card(BaseModel):
    """A single piece of evidence (a 'card' in debate terminology)."""
    cite_id: Optional[int] = None
    tag: str = Field(description="The tagline / claim the card supports")
    author: str = Field(default="", description="Author last name + year")
    cite: str = Field(default="", description="Full bibliographic citation")
    body: str = Field(default="", description="The card text (underlined/highlighted)")
    source_url: Optional[str] = None


class Contention(BaseModel):
    """A contention (major argument block) within a case."""
    label: str = Field(description="e.g. 'C1: Moral Obligation'")
    claim: str = Field(description="The thesis claim of this contention")
    cards: list[Card] = Field(default_factory=list)
    analytics: list[str] = Field(
        default_factory=list,
        description="Non-carded analytical arguments",
    )


class Framework(BaseModel):
    """The value/criterion or philosophical framework of a case."""
    value: Optional[str] = Field(None, description="e.g. 'Justice', 'Morality'")
    criterion: Optional[str] = Field(None, description="e.g. 'Maximizing Welfare'")
    philosopher: Optional[str] = Field(None, description="Primary philosopher invoked")
    description: str = Field(default="", description="Explanation of the framework")
    cards: list[Card] = Field(default_factory=list)


class Case(BaseModel):
    """A complete LD debate case (Aff or Neg)."""
    case_id: Optional[str] = None
    topic: str = Field(description="The resolution text")
    side: Side
    style: Optional[DebateStyle] = None
    framework: Optional[Framework] = None
    contentions: list[Contention] = Field(default_factory=list)
    underview: list[str] = Field(
        default_factory=list,
        description="Spikes, observations, or underview arguments",
    )
    full_text: str = Field(default="", description="Raw full text of the case")
    word_count: Optional[int] = None
    estimated_speech_time_seconds: Optional[int] = None


class Block(BaseModel):
    """A pre-written response block (answers to a specific argument)."""
    target_argument: str = Field(description="What argument this block answers")
    responses: list[str] = Field(description="Individual responses/answers")
    cards: list[Card] = Field(default_factory=list)


# ─── Round-Level Data ─────────────────────────────────────────────────────────

class Round(BaseModel):
    """A single debate round from disclosure."""
    round_id: Optional[int] = None
    tournament: str
    round_name: str = Field(description="e.g. 'R1', 'Quarters', 'Finals'")
    side: Side
    opponent: Optional[str] = None
    judge: Optional[str] = None
    opensource_url: Optional[str] = Field(
        None, description="Link to open-sourced document"
    )
    cites: list[Card] = Field(default_factory=list)
    report: Optional[str] = Field(None, description="Round report / RFD")


class TeamRecord(BaseModel):
    """A team's full disclosure record for a season."""
    team_id: Optional[int] = None
    school: str
    debater_name: str
    caselist_slug: str = Field(description="e.g. 'hsld26'")
    rounds: list[Round] = Field(default_factory=list)
    aff_cases: list[Case] = Field(default_factory=list)
    neg_cases: list[Case] = Field(default_factory=list)
    cites: list[Card] = Field(default_factory=list, description="All disclosed cites for this team")


# ─── Topic-Level Data ─────────────────────────────────────────────────────────

class Topic(BaseModel):
    """An NSDA LD resolution."""
    resolution: str
    season: str = Field(description="e.g. '2025-2026'")
    months: str = Field(description="e.g. 'January/February'")
    year: int
    aff_ground: Optional[str] = Field(
        None, description="Summary of typical Aff strategies"
    )
    neg_ground: Optional[str] = Field(
        None, description="Summary of typical Neg strategies"
    )


# ─── Judge Data ───────────────────────────────────────────────────────────────

class JudgeParadigm(BaseModel):
    """A judge's paradigm / judging philosophy from Tabroom."""
    judge_name: str
    judge_type: Optional[JudgeType] = None
    paradigm_text: str = Field(description="Full paradigm text")
    speed_preference: Optional[str] = Field(
        None, description="e.g. 'slow', 'moderate', 'fast', 'any speed'"
    )
    theory_preference: Optional[str] = Field(
        None, description="e.g. 'only if egregious', 'will vote on it'"
    )
    k_preference: Optional[str] = Field(
        None, description="e.g. 'love Ks', 'not familiar', 'no Ks'"
    )
    tricks_preference: Optional[str] = Field(
        None, description="e.g. 'will not vote on tricks', 'fine with it'"
    )
    notes: Optional[str] = None


# ─── Open Evidence / Camp Files ───────────────────────────────────────────────

class OpenEvFile(BaseModel):
    """A file from the Open Evidence project (camp-produced evidence)."""
    openev_id: Optional[int] = None
    title: str
    path: str
    year: int
    camp: str
    lab: Optional[str] = None
    tags: dict = Field(default_factory=dict)
    filename: str
    content: Optional[str] = Field(
        None, description="Parsed text content of the file"
    )


# ─── Training Data Models ─────────────────────────────────────────────────────

class InstructionPair(BaseModel):
    """A single instruction-tuning training example."""
    instruction: str = Field(description="The user prompt / question")
    input_context: str = Field(
        default="",
        description="Optional context (e.g. a case to analyze)",
    )
    response: str = Field(description="The ideal assistant response")
    category: str = Field(
        description="e.g. 'case_analysis', 'rebuttal', 'cross_ex', 'judge_adaptation'"
    )
    difficulty: str = Field(
        default="intermediate",
        description="novice / intermediate / advanced / toc_level",
    )
    topic: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
