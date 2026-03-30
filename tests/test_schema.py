"""
Tests for data_pipeline/schema.py — Pydantic models and enums.
"""

import pytest
from datetime import datetime
from data_pipeline.schema import (
    Side,
    DebateStyle,
    JudgeType,
    CampSource,
    Card,
    Contention,
    Framework,
    Case,
    Block,
    Round,
    TeamRecord,
    Topic,
    JudgeParadigm,
    OpenEvFile,
    InstructionPair,
)


# ─── Enum Tests ───────────────────────────────────────────────────────────────

class TestSideEnum:
    def test_aff_value(self):
        assert Side.AFF == "Aff"

    def test_neg_value(self):
        assert Side.NEG == "Neg"

    def test_side_members(self):
        assert set(Side) == {Side.AFF, Side.NEG}


class TestDebateStyleEnum:
    def test_phil_value(self):
        assert DebateStyle.PHIL == "philosophy"

    def test_larp_value(self):
        assert DebateStyle.LARP == "larp"

    def test_tricks_value(self):
        assert DebateStyle.TRICKS == "tricks"

    def test_k_value(self):
        assert DebateStyle.K == "kritik"

    def test_theory_value(self):
        assert DebateStyle.THEORY == "theory"

    def test_traditional_value(self):
        assert DebateStyle.TRADITIONAL == "traditional"


class TestJudgeTypeEnum:
    def test_lay(self):
        assert JudgeType.LAY == "lay"

    def test_flow(self):
        assert JudgeType.FLOW == "flow"

    def test_progressive(self):
        assert JudgeType.PROGRESSIVE == "progressive"

    def test_traditional(self):
        assert JudgeType.TRADITIONAL == "traditional"

    def test_flay(self):
        assert JudgeType.FLAY == "flay"


class TestCampSourceEnum:
    def test_nsd(self):
        assert CampSource.NSD == "NSD"

    def test_snfi(self):
        assert CampSource.SNFI == "SNFI"

    def test_harvard(self):
        assert CampSource.HARVARD == "Harvard"

    def test_utd(self):
        assert CampSource.UTD == "UTD"

    def test_vbi(self):
        assert CampSource.VBI == "VBI"

    def test_isd(self):
        assert CampSource.ISD == "ISD"

    def test_other(self):
        assert CampSource.OTHER == "Other"


# ─── Model Tests ─────────────────────────────────────────────────────────────

class TestCard:
    def test_basic_instantiation(self):
        card = Card(tag="Rehabilitation reduces recidivism", author="Smith 24", cite="Smith '24 — Journal", body="Card text here.")
        assert card.tag == "Rehabilitation reduces recidivism"
        assert card.author == "Smith 24"
        assert card.cite == "Smith '24 — Journal"
        assert card.body == "Card text here."

    def test_optional_fields(self):
        card = Card(tag="Some tag")
        assert card.cite_id is None
        assert card.source_url is None
        assert card.author == ""
        assert card.body == ""

    def test_with_source_url(self):
        card = Card(tag="Tag", source_url="https://example.com", cite_id=42)
        assert card.source_url == "https://example.com"
        assert card.cite_id == 42


class TestContention:
    def test_basic_instantiation(self):
        card = Card(tag="Evidence tag", body="body")
        c = Contention(label="C1: Rights", claim="Rights are foundational", cards=[card])
        assert c.label == "C1: Rights"
        assert c.claim == "Rights are foundational"
        assert len(c.cards) == 1

    def test_defaults(self):
        c = Contention(label="C1", claim="Some claim")
        assert c.cards == []
        assert c.analytics == []

    def test_analytics_list(self):
        c = Contention(label="C2", claim="Claim", analytics=["Analytic one", "Analytic two"])
        assert len(c.analytics) == 2


class TestFramework:
    def test_basic_instantiation(self):
        fw = Framework(value="Justice", criterion="Maximizing Welfare", description="Kantian framework")
        assert fw.value == "Justice"
        assert fw.criterion == "Maximizing Welfare"
        assert fw.description == "Kantian framework"

    def test_optional_fields(self):
        fw = Framework()
        assert fw.value is None
        assert fw.criterion is None
        assert fw.philosopher is None
        assert fw.cards == []

    def test_with_philosopher(self):
        fw = Framework(value="Morality", philosopher="Kant")
        assert fw.philosopher == "Kant"


class TestCase:
    def test_aff_case(self):
        case = Case(topic="Resolved: blah blah", side=Side.AFF)
        assert case.side == Side.AFF
        assert case.topic == "Resolved: blah blah"

    def test_neg_case(self):
        case = Case(topic="Resolved: blah blah", side=Side.NEG)
        assert case.side == Side.NEG

    def test_with_framework_and_contentions(self):
        fw = Framework(value="Justice")
        c1 = Contention(label="C1", claim="Rights matter")
        case = Case(
            topic="Test resolution",
            side=Side.AFF,
            framework=fw,
            contentions=[c1],
            style=DebateStyle.PHIL,
        )
        assert case.framework.value == "Justice"
        assert len(case.contentions) == 1
        assert case.style == DebateStyle.PHIL

    def test_defaults(self):
        case = Case(topic="T", side=Side.AFF)
        assert case.case_id is None
        assert case.style is None
        assert case.framework is None
        assert case.contentions == []
        assert case.underview == []
        assert case.full_text == ""
        assert case.word_count is None


class TestBlock:
    def test_basic_instantiation(self):
        block = Block(
            target_argument="Util",
            responses=["Response one", "Response two"],
        )
        assert block.target_argument == "Util"
        assert len(block.responses) == 2
        assert block.cards == []

    def test_with_cards(self):
        card = Card(tag="Block card", body="body")
        block = Block(target_argument="A2: Kant", responses=["First response"], cards=[card])
        assert len(block.cards) == 1


class TestRound:
    def test_aff_round(self):
        r = Round(tournament="State", round_name="R1", side=Side.AFF)
        assert r.side == Side.AFF
        assert r.tournament == "State"
        assert r.round_name == "R1"

    def test_neg_round(self):
        r = Round(tournament="Nationals", round_name="Finals", side=Side.NEG)
        assert r.side == Side.NEG

    def test_defaults(self):
        r = Round(tournament="T", round_name="R1", side=Side.AFF)
        assert r.round_id is None
        assert r.opponent is None
        assert r.judge is None
        assert r.opensource_url is None
        assert r.cites == []
        assert r.report is None

    def test_with_all_fields(self):
        card = Card(tag="Tag", body="body")
        r = Round(
            tournament="Regionals",
            round_name="Quarters",
            side=Side.NEG,
            opponent="John Doe",
            judge="Jane Smith",
            cites=[card],
            report="Judge report here",
        )
        assert r.opponent == "John Doe"
        assert r.judge == "Jane Smith"
        assert len(r.cites) == 1
        assert r.report == "Judge report here"


class TestTeamRecord:
    def test_basic_instantiation(self):
        tr = TeamRecord(school="Lincoln High", debater_name="Alice", caselist_slug="hsld25")
        assert tr.school == "Lincoln High"
        assert tr.debater_name == "Alice"
        assert tr.caselist_slug == "hsld25"

    def test_cites_field_is_list_of_card(self):
        """TeamRecord must have a cites field that is a list of Card."""
        card = Card(tag="Evidence tag", body="body")
        tr = TeamRecord(
            school="School",
            debater_name="Bob",
            caselist_slug="hsld25",
            cites=[card],
        )
        assert len(tr.cites) == 1
        assert isinstance(tr.cites[0], Card)
        assert tr.cites[0].tag == "Evidence tag"

    def test_defaults(self):
        tr = TeamRecord(school="S", debater_name="D", caselist_slug="c")
        assert tr.team_id is None
        assert tr.rounds == []
        assert tr.aff_cases == []
        assert tr.neg_cases == []
        assert tr.cites == []


class TestTopic:
    def test_basic_instantiation(self):
        topic = Topic(
            resolution="Resolved: The US ought to prioritize...",
            season="2025-2026",
            months="January/February",
            year=2026,
        )
        assert topic.resolution == "Resolved: The US ought to prioritize..."
        assert topic.year == 2026

    def test_optional_fields(self):
        topic = Topic(resolution="R", season="2025-2026", months="Jan/Feb", year=2025)
        assert topic.aff_ground is None
        assert topic.neg_ground is None


class TestJudgeParadigm:
    def test_basic_instantiation(self):
        jp = JudgeParadigm(judge_name="Dr. Smith", paradigm_text="I flow everything.")
        assert jp.judge_name == "Dr. Smith"
        assert jp.paradigm_text == "I flow everything."

    def test_with_judge_type(self):
        jp = JudgeParadigm(
            judge_name="Alice",
            paradigm_text="I am a traditional judge.",
            judge_type=JudgeType.TRADITIONAL,
        )
        assert jp.judge_type == JudgeType.TRADITIONAL

    def test_optional_preferences(self):
        jp = JudgeParadigm(judge_name="Bob", paradigm_text="text")
        assert jp.speed_preference is None
        assert jp.theory_preference is None
        assert jp.k_preference is None
        assert jp.tricks_preference is None
        assert jp.notes is None


class TestOpenEvFile:
    def test_basic_instantiation(self):
        oef = OpenEvFile(
            title="Neg File on Rehabilitation",
            path="/openev/2024/NSD/neg.docx",
            year=2024,
            camp="NSD",
            filename="neg.docx",
        )
        assert oef.title == "Neg File on Rehabilitation"
        assert oef.year == 2024
        assert oef.camp == "NSD"
        assert oef.filename == "neg.docx"

    def test_optional_fields(self):
        oef = OpenEvFile(title="T", path="/p", year=2023, camp="VBI", filename="f.docx")
        assert oef.openev_id is None
        assert oef.lab is None
        assert oef.content is None
        assert oef.tags == {}


class TestInstructionPair:
    def test_basic_instantiation(self):
        ip = InstructionPair(
            instruction="Write an aff case on this topic.",
            response="Here is the aff case...",
            category="case_analysis",
        )
        assert ip.instruction == "Write an aff case on this topic."
        assert ip.response == "Here is the aff case..."
        assert ip.category == "case_analysis"

    def test_defaults(self):
        ip = InstructionPair(
            instruction="Question",
            response="Answer",
            category="rebuttal",
        )
        assert ip.input_context == ""
        assert ip.difficulty == "intermediate"
        assert ip.topic is None
        assert ip.metadata == {}
        assert isinstance(ip.created_at, datetime)
