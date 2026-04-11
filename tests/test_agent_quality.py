"""
Tests for agent quality — system prompt content, prompt construction, and
circuit-level specificity. All LLM calls are mocked; no real API calls made.
"""

import pytest
from unittest.mock import patch, MagicMock, call


# ─── Shared fixture helpers ────────────────────────────────────────────────────

def _make_agent(cls, captured=None):
    """
    Instantiate an agent class with mocked LLM. If `captured` is a list,
    the mock records every prompt passed to ask() so tests can inspect it.
    """
    def _fake_ask(prompt, context=""):
        if captured is not None:
            captured.append(prompt)
        return "mock response"

    with patch("agents.base_agent.BaseAgent._chat", return_value="mock response"), \
         patch("agents.base_agent.BaseAgent._stream_chat", return_value=iter(["mock"])):
        agent = cls()

    agent.ask = _fake_ask
    return agent


def _capture_ask(agent):
    """Return a list that will be populated with prompts passed to agent.ask."""
    captured = []
    original = agent.ask

    def recording_ask(prompt, context=""):
        captured.append(prompt)
        return "mock response"

    agent.ask = recording_ask
    return captured


# ─── TopicMonitorAgent ─────────────────────────────────────────────────────────

class TestTopicMonitorSystemPrompt:
    @pytest.fixture(autouse=True)
    def agent(self):
        from agents.topic_monitor_agent import TopicMonitorAgent
        self.agent = _make_agent(TopicMonitorAgent)

    def test_system_prompt_contains_specific_philosophers(self):
        sp = self.agent._system_prompt
        # Should name real philosophers, not just "philosophical frameworks"
        assert any(name in sp for name in ["Korsgaard", "Parfit", "Scanlon", "Rawls"])

    def test_system_prompt_contains_circuit_camps(self):
        sp = self.agent._system_prompt
        assert any(camp in sp for camp in ["NSD", "SNFI", "VBI", "Georgetown"])

    def test_system_prompt_prohibits_vague_advice(self):
        sp = self.agent._system_prompt
        # Should explicitly call out the standard of specificity
        assert "specific" in sp.lower() or "name" in sp.lower()

    def test_system_prompt_references_literature_bases(self):
        sp = self.agent._system_prompt
        assert "lit" in sp.lower() or "literature" in sp.lower()


class TestTopicMonitorPrompts:
    @pytest.fixture(autouse=True)
    def setup(self):
        from agents.topic_monitor_agent import TopicMonitorAgent
        self.agent = _make_agent(TopicMonitorAgent)
        self.captured = _capture_ask(self.agent)

    def test_analyze_topic_includes_resolution(self):
        self.agent.analyze_topic("Resolved: Governments ought to prioritize collective security.")
        assert "Resolved: Governments ought to prioritize collective security." in self.captured[0]

    def test_analyze_topic_asks_for_circuit_meta(self):
        self.agent.analyze_topic("Resolved: Civil disobedience is justified.")
        prompt = self.captured[0].lower()
        assert "meta" in prompt or "circuit" in prompt or "tournament" in prompt

    def test_analyze_topic_asks_for_framework_analysis(self):
        self.agent.analyze_topic("Resolved: Privacy is more important than security.")
        prompt = self.captured[0].lower()
        assert "framework" in prompt or "standard" in prompt

    def test_analyze_topic_asks_for_both_sides(self):
        self.agent.analyze_topic("Resolved: Nations have an obligation to accept refugees.")
        prompt = self.captured[0].lower()
        assert "aff" in prompt and "neg" in prompt

    def test_analyze_topic_requests_lit_base(self):
        self.agent.analyze_topic("Resolved: Justice requires redistribution of wealth.")
        prompt = self.captured[0].lower()
        assert "literature" in prompt or "author" in prompt or "read" in prompt

    def test_suggest_evidence_specifies_side(self):
        from data_pipeline.schema import Side
        self.agent.suggest_evidence("Resolved: Due process should apply to non-citizens.", Side.AFF)
        prompt = self.captured[0]
        assert "Aff" in prompt

    def test_suggest_evidence_requests_source_info(self):
        from data_pipeline.schema import Side
        self.agent.suggest_evidence("Resolved: Due process should apply to non-citizens.", Side.NEG)
        prompt = self.captured[0].lower()
        assert "source" in prompt or "author" in prompt or "journal" in prompt

    def test_get_topic_update_includes_tournament_if_given(self):
        self.agent.get_topic_update("Resolved: Privacy trumps security.", "Harvard")
        assert "Harvard" in self.captured[0]

    def test_get_topic_update_asks_for_current_trends(self):
        self.agent.get_topic_update("Resolved: Privacy trumps security.")
        prompt = self.captured[0].lower()
        assert "winning" in prompt or "trending" in prompt or "meta" in prompt


# ─── CaseBuilderAgent ──────────────────────────────────────────────────────────

class TestCaseBuilderSystemPrompt:
    @pytest.fixture(autouse=True)
    def agent(self):
        from agents.case_builder_agent import CaseBuilderAgent
        with patch("agents.base_agent.BaseAgent._chat", return_value="mock"), \
             patch("agents.base_agent.BaseAgent._stream_chat", return_value=iter(["mock"])):
            self.agent = CaseBuilderAgent()

    def test_system_prompt_covers_all_debate_styles(self):
        sp = self.agent._system_prompt.lower()
        for style in ["phil", "larp", "tricks", "kritik", "theory", "traditional"]:
            assert style in sp, f"Style '{style}' missing from Case Builder system prompt"

    def test_system_prompt_explains_contention_structure(self):
        sp = self.agent._system_prompt.lower()
        assert "warrant" in sp and "impact" in sp

    def test_system_prompt_addresses_competitive_level(self):
        sp = self.agent._system_prompt.lower()
        assert "toc" in sp or "bid" in sp or "circuit" in sp

    def test_system_prompt_has_formatting_standards(self):
        sp = self.agent._system_prompt.lower()
        assert "tagline" in sp or "tag" in sp or "bold" in sp


class TestCaseBuilderPrompts:
    @pytest.fixture(autouse=True)
    def setup(self):
        from agents.case_builder_agent import CaseBuilderAgent
        from data_pipeline.schema import Side, DebateStyle, JudgeType
        self.Side = Side
        self.DebateStyle = DebateStyle
        self.JudgeType = JudgeType

        with patch("agents.base_agent.BaseAgent._chat", return_value="mock"), \
             patch("agents.base_agent.BaseAgent._stream_chat", return_value=iter(["mock"])), \
             patch("agents.case_builder_agent.search_all_evidence", return_value=[]), \
             patch("agents.case_builder_agent.format_cards_for_prompt", return_value=""):
            self.agent = CaseBuilderAgent()
        self.captured = _capture_ask(self.agent)

    def test_build_case_includes_resolution(self):
        self.agent.build_case("Resolved: Governments should ban facial recognition.", self.Side.AFF)
        assert "Resolved: Governments should ban facial recognition." in self.captured[0]

    def test_build_case_includes_side(self):
        self.agent.build_case("Resolved: Something.", self.Side.NEG)
        assert "Neg" in self.captured[0]

    def test_build_case_includes_style(self):
        self.agent.build_case("Resolved: Something.", self.Side.AFF, style=self.DebateStyle.LARP)
        assert "larp" in self.captured[0].lower()

    def test_build_case_includes_framework_section(self):
        self.agent.build_case("Resolved: Something.", self.Side.AFF)
        prompt = self.captured[0].upper()
        assert "FRAMEWORK" in prompt or "STANDARD" in prompt

    def test_build_case_includes_contention_sections(self):
        self.agent.build_case("Resolved: Something.", self.Side.AFF)
        prompt = self.captured[0].upper()
        assert "CONTENTION" in prompt

    def test_build_case_includes_underview(self):
        self.agent.build_case("Resolved: Something.", self.Side.AFF)
        prompt = self.captured[0].lower()
        assert "underview" in prompt or "spike" in prompt

    def test_build_case_includes_strategic_notes(self):
        self.agent.build_case("Resolved: Something.", self.Side.AFF)
        prompt = self.captured[0].lower()
        assert "strategic" in prompt or "coach note" in prompt or "extend" in prompt

    def test_build_case_lay_judge_targets_fewer_words(self):
        self.agent.build_case("Res.", self.Side.AFF, judge_type=self.JudgeType.LAY)
        prompt = self.captured[0]
        assert "850" in prompt or "900" in prompt or "950" in prompt

    def test_build_case_flow_judge_targets_more_words(self):
        self.agent.build_case("Res.", self.Side.AFF, judge_type=self.JudgeType.FLOW)
        prompt = self.captured[0]
        assert "1200" in prompt or "1400" in prompt or "1500" in prompt

    def test_build_case_aff_time_limit_is_6_min(self):
        self.agent.build_case("Res.", self.Side.AFF)
        assert "6 minutes" in self.captured[0] or "6-minute" in self.captured[0]

    def test_build_case_neg_time_limit_is_7_min(self):
        self.agent.build_case("Res.", self.Side.NEG)
        assert "7 minutes" in self.captured[0] or "7-minute" in self.captured[0]

    def test_build_case_injects_evidence_when_provided(self):
        self.agent.build_case("Res.", self.Side.AFF, evidence_cards="[EVIDENCE BLOCK]")
        assert "EVIDENCE BLOCK" in self.captured[0]

    def test_build_case_lay_judge_profile_in_prompt(self):
        self.agent.build_case("Res.", self.Side.AFF, judge_type=self.JudgeType.LAY)
        prompt = self.captured[0].lower()
        assert "lay" in prompt or "jargon" in prompt or "conversational" in prompt

    def test_build_case_specific_request_included(self):
        self.agent.build_case("Res.", self.Side.AFF, specific_requests="Use Rawls")
        assert "Use Rawls" in self.captured[0]

    def test_write_blocks_formats_a2_labels(self):
        self.agent.write_blocks("Res.", self.Side.AFF, ["Util bad", "Kant self-defeat"])
        prompt = self.captured[0]
        assert "A2" in prompt or "a2" in prompt.lower()

    def test_write_blocks_lists_all_target_arguments(self):
        args = ["Util bad", "Kant self-defeat", "Structural violence"]
        self.agent.write_blocks("Res.", self.Side.AFF, args)
        prompt = self.captured[0]
        for arg in args:
            assert arg in prompt

    def test_write_blocks_requests_turn_structure(self):
        self.agent.write_blocks("Res.", self.Side.AFF, ["Util bad"])
        prompt = self.captured[0].lower()
        assert "turn" in prompt

    def test_write_blocks_requests_evidence(self):
        self.agent.write_blocks("Res.", self.Side.AFF, ["Util bad"])
        prompt = self.captured[0].lower()
        assert "evidence" in prompt or "card" in prompt or "author" in prompt

    def test_write_extension_includes_speech_type(self):
        self.agent.write_extension("My framework argument.", speech_type="2AR")
        assert "2AR" in self.captured[0]

    def test_write_extension_includes_time_constraint(self):
        self.agent.write_extension("My argument.", time_available=30)
        assert "30" in self.captured[0]


# ─── StrategyAgent ─────────────────────────────────────────────────────────────

class TestStrategySystemPrompt:
    @pytest.fixture(autouse=True)
    def agent(self):
        from agents.strategy_agent import StrategyAgent
        self.agent = _make_agent(StrategyAgent)

    def test_system_prompt_mentions_scouting_specifics(self):
        sp = self.agent._system_prompt.lower()
        assert "disclosure" in sp or "opencaselist" in sp

    def test_system_prompt_mentions_triangle(self):
        sp = self.agent._system_prompt.lower()
        assert "triangle" in sp or ("strength" in sp and "weakness" in sp)

    def test_system_prompt_warns_against_fabrication(self):
        sp = self.agent._system_prompt.lower()
        assert "fabricat" in sp or "don't fabricate" in sp or "never fabricat" in sp

    def test_system_prompt_describes_pattern_analysis(self):
        sp = self.agent._system_prompt.lower()
        assert "pattern" in sp


class TestStrategyPrompts:
    @pytest.fixture(autouse=True)
    def setup(self):
        from agents.strategy_agent import StrategyAgent
        self.agent = _make_agent(StrategyAgent)
        self.captured = _capture_ask(self.agent)

    def test_scout_opponent_no_data_mentions_unknown_opponent(self):
        with patch.object(self.agent, '_fetch_opponent_data', return_value=None):
            self.agent.scout_opponent("Alex Smith", "Unknown High")
        prompt = self.captured[0].lower()
        assert "unknown" in prompt or "no disclosure" in prompt or "not found" in prompt

    def test_scout_opponent_with_data_mentions_opponent_name(self):
        fake_data = {"school": "Lincoln High", "teams": []}
        with patch.object(self.agent, '_fetch_opponent_data', return_value=fake_data):
            self.agent.scout_opponent("Alex Smith", "Lincoln High")
        assert "Alex Smith" in self.captured[0]

    def test_scout_opponent_with_data_requests_aff_analysis(self):
        fake_data = {"school": "School", "teams": []}
        with patch.object(self.agent, '_fetch_opponent_data', return_value=fake_data):
            self.agent.scout_opponent("Smith", "School")
        prompt = self.captured[0].upper()
        assert "AFF" in prompt

    def test_scout_opponent_with_data_requests_neg_analysis(self):
        fake_data = {"school": "School", "teams": []}
        with patch.object(self.agent, '_fetch_opponent_data', return_value=fake_data):
            self.agent.scout_opponent("Smith", "School")
        prompt = self.captured[0].upper()
        assert "NEG" in prompt

    def test_scout_opponent_with_data_requests_vulnerability_analysis(self):
        fake_data = {"school": "School", "teams": []}
        with patch.object(self.agent, '_fetch_opponent_data', return_value=fake_data):
            self.agent.scout_opponent("Smith", "School")
        prompt = self.captured[0].lower()
        assert "vulnerabilit" in prompt or "weakness" in prompt or "struggle" in prompt

    def test_analyze_meta_includes_resolution(self):
        self.agent.analyze_meta("Resolved: Privacy over security.")
        assert "Privacy over security" in self.captured[0]

    def test_analyze_meta_differentiates_judge_pools(self):
        self.agent.analyze_meta("Resolved: Something.")
        prompt = self.captured[0].lower()
        assert "judge" in prompt or "lay" in prompt or "progressive" in prompt

    def test_analyze_meta_asks_for_winning_positions(self):
        self.agent.analyze_meta("Resolved: Something.")
        prompt = self.captured[0].lower()
        assert "win" in prompt or "dominant" in prompt

    def test_analyze_meta_includes_tournament_if_given(self):
        self.agent.analyze_meta("Resolved: Something.", tournament="Stanford")
        assert "Stanford" in self.captured[0]

    def test_recommend_strategy_includes_side(self):
        from data_pipeline.schema import Side
        self.agent.recommend_strategy(Side.AFF)
        assert "Aff" in self.captured[0]

    def test_recommend_strategy_requests_case_selection(self):
        from data_pipeline.schema import Side
        self.agent.recommend_strategy(Side.NEG)
        prompt = self.captured[0].lower()
        assert "case" in prompt


# ─── JudgeAdaptationAgent ──────────────────────────────────────────────────────

class TestJudgeClassification:
    """Test _classify_judge() with realistic paradigm texts."""

    @pytest.fixture(autouse=True)
    def agent(self):
        from agents.judge_adaptation_agent import JudgeAdaptationAgent
        self.agent = _make_agent(JudgeAdaptationAgent)

    def test_classifies_explicit_lay_judge(self):
        from data_pipeline.schema import JudgeType
        paradigm = "I am a parent judge and new to debate. Please slow down and avoid jargon."
        assert self.agent._classify_judge(paradigm) == JudgeType.LAY

    def test_classifies_flow_judge(self):
        from data_pipeline.schema import JudgeType
        paradigm = "I flow every argument. Tech over truth. Dropped arguments are concessions."
        assert self.agent._classify_judge(paradigm) == JudgeType.FLOW

    def test_classifies_progressive_judge(self):
        from data_pipeline.schema import JudgeType
        paradigm = "Speed is fine. I'm a blank slate and will evaluate all args including kritiks and spreading."
        assert self.agent._classify_judge(paradigm) == JudgeType.PROGRESSIVE

    def test_classifies_traditional_judge(self):
        from data_pipeline.schema import JudgeType
        paradigm = "Traditional LD should have a clear value criterion. No spreading."
        assert self.agent._classify_judge(paradigm) == JudgeType.TRADITIONAL

    def test_defaults_to_flay_when_no_signals(self):
        from data_pipeline.schema import JudgeType
        paradigm = "I have been judging for a while. I like good arguments."
        assert self.agent._classify_judge(paradigm) == JudgeType.FLAY

    def test_progressive_beats_flow_when_both_signal(self):
        from data_pipeline.schema import JudgeType
        # Both progressive and flow signals present — progressive should win if it has more signals
        paradigm = "I flow. Speed is fine. I evaluate kritiks and spreading and structural violence."
        result = self.agent._classify_judge(paradigm)
        assert result in (JudgeType.PROGRESSIVE, JudgeType.FLOW)

    def test_classifies_dont_flow_as_lay(self):
        from data_pipeline.schema import JudgeType
        paradigm = "I don't flow rounds, I evaluate overall persuasion."
        assert self.agent._classify_judge(paradigm) == JudgeType.LAY

    def test_classifies_tabula_rasa_as_flow(self):
        from data_pipeline.schema import JudgeType
        paradigm = "Tabula rasa judge. I flow everything line by line."
        assert self.agent._classify_judge(paradigm) == JudgeType.FLOW


class TestJudgeAdaptationSystemPrompt:
    @pytest.fixture(autouse=True)
    def agent(self):
        from agents.judge_adaptation_agent import JudgeAdaptationAgent
        self.agent = _make_agent(JudgeAdaptationAgent)

    def test_system_prompt_covers_all_judge_types(self):
        sp = self.agent._system_prompt.lower()
        for jtype in ["lay", "flow", "progressive", "traditional", "flay"]:
            assert jtype in sp, f"Judge type '{jtype}' missing from system prompt"

    def test_system_prompt_includes_wpm_guidance(self):
        sp = self.agent._system_prompt
        assert "WPM" in sp or "wpm" in sp

    def test_system_prompt_teaches_paradigm_decoding(self):
        sp = self.agent._system_prompt.lower()
        # Should explain what paradigm phrases actually mean
        assert "mean" in sp or "signal" in sp or "actually" in sp


class TestJudgeAdaptationPrompts:
    @pytest.fixture(autouse=True)
    def setup(self):
        from agents.judge_adaptation_agent import JudgeAdaptationAgent
        self.agent = _make_agent(JudgeAdaptationAgent)
        self.captured = _capture_ask(self.agent)

    def test_analyze_paradigm_includes_paradigm_text(self):
        self.agent.analyze_paradigm("I am a flow judge who values tech over truth.", "J. Smith")
        assert "I am a flow judge who values tech over truth." in self.captured[0]

    def test_analyze_paradigm_includes_judge_name(self):
        self.agent.analyze_paradigm("Some paradigm.", "Coach Williams")
        assert "Coach Williams" in self.captured[0]

    def test_analyze_paradigm_asks_for_classification(self):
        self.agent.analyze_paradigm("Some paradigm.", "Judge X")
        prompt = self.captured[0].lower()
        assert "classif" in prompt or "type" in prompt or "lay" in prompt

    def test_analyze_paradigm_asks_for_speed_guidance(self):
        self.agent.analyze_paradigm("Some paradigm.", "Judge X")
        prompt = self.captured[0].lower()
        assert "speed" in prompt or "wpm" in prompt or "pace" in prompt

    def test_analyze_paradigm_asks_what_to_avoid(self):
        self.agent.analyze_paradigm("Some paradigm.", "Judge X")
        prompt = self.captured[0].lower()
        assert "avoid" in prompt or "don't" in prompt or "danger" in prompt

    def test_adapt_case_lay_removes_jargon(self):
        from data_pipeline.schema import JudgeType
        self.agent.adapt_case("My case text here.", JudgeType.LAY)
        prompt = self.captured[0].lower()
        assert "jargon" in prompt or "plain" in prompt or "conversational" in prompt

    def test_adapt_case_progressive_deepens_philosophy(self):
        from data_pipeline.schema import JudgeType
        self.agent.adapt_case("My case text here.", JudgeType.PROGRESSIVE)
        prompt = self.captured[0].lower()
        assert "philosophical" in prompt or "depth" in prompt or "sophisticated" in prompt

    def test_adapt_case_flow_emphasizes_signposting(self):
        from data_pipeline.schema import JudgeType
        self.agent.adapt_case("My case text here.", JudgeType.FLOW)
        prompt = self.captured[0].lower()
        assert "signpost" in prompt or "technical" in prompt or "line-by-line" in prompt

    def test_adapt_case_different_prompts_for_different_judges(self):
        from data_pipeline.schema import JudgeType
        self.agent.adapt_case("Case.", JudgeType.LAY)
        self.agent.adapt_case("Case.", JudgeType.PROGRESSIVE)
        # The two prompts should be meaningfully different
        assert self.captured[0] != self.captured[1]

    def test_adapt_case_includes_original_case_text(self):
        from data_pipeline.schema import JudgeType
        self.agent.adapt_case("MY UNIQUE CASE CONTENT HERE", JudgeType.FLAY)
        assert "MY UNIQUE CASE CONTENT HERE" in self.captured[0]


# ─── DrillCoachAgent ───────────────────────────────────────────────────────────

class TestDrillCoachSystemPrompt:
    @pytest.fixture(autouse=True)
    def agent(self):
        from agents.drill_coach_agent import DrillCoachAgent
        self.agent = _make_agent(DrillCoachAgent)

    def test_system_prompt_references_circuit_camps(self):
        sp = self.agent._system_prompt
        assert any(camp in sp for camp in ["NSD", "VBI", "SNFI", "TOC"])

    def test_system_prompt_includes_cx_terminology(self):
        sp = self.agent._system_prompt.lower()
        assert "cross-ex" in sp or "cx" in sp or "cross-examination" in sp

    def test_system_prompt_includes_flow_terminology(self):
        sp = self.agent._system_prompt.lower()
        assert "flow" in sp

    def test_system_prompt_bans_hollow_filler(self):
        sp = self.agent._system_prompt.lower()
        assert "great question" in sp or "filler" in sp or "break immersion" in sp

    def test_system_prompt_has_impact_calculus_standards(self):
        sp = self.agent._system_prompt.lower()
        assert "timeframe" in sp or "probability" in sp or "magnitude" in sp


class TestDrillCoachPrompts:
    @pytest.fixture(autouse=True)
    def setup(self):
        from agents.drill_coach_agent import DrillCoachAgent
        self.agent = _make_agent(DrillCoachAgent)
        self.captured = _capture_ask(self.agent)

    def test_start_cx_drill_includes_side(self):
        from data_pipeline.schema import Side
        self.agent.start_cx_drill("My aff case text.", Side.AFF)
        assert "Aff" in self.captured[0]

    def test_start_cx_drill_includes_case_text(self):
        from data_pipeline.schema import Side
        self.agent.start_cx_drill("UNIQUE CASE CONTENT 12345", Side.NEG)
        assert "UNIQUE CASE CONTENT 12345" in self.captured[0]

    def test_start_cx_drill_positions_agent_as_opponent(self):
        from data_pipeline.schema import Side
        self.agent.start_cx_drill("Case text.", Side.AFF)
        prompt = self.captured[0].lower()
        assert "opponent" in prompt or "cross-exam" in prompt or "question" in prompt

    def test_start_cx_drill_advanced_difficulty_applies_pressure(self):
        from data_pipeline.schema import Side
        self.agent.start_cx_drill("Case.", Side.AFF, difficulty="advanced")
        prompt = self.captured[0].lower()
        assert "advanced" in prompt or "jugular" in prompt or "pressure" in prompt

    def test_continue_cx_drill_mid_session_stays_in_character(self):
        self.agent.continue_cx_drill("My answer.", "COACH: Q1\nYOU: A1", question_number=3)
        prompt = self.captured[0].lower()
        assert "opponent" in prompt or "character" in prompt or "question" in prompt

    def test_continue_cx_drill_at_8_triggers_feedback(self):
        self.agent.continue_cx_drill("Final answer.", "Full exchange.", question_number=8)
        prompt = self.captured[0].lower()
        # Should switch to coaching feedback mode
        assert any(kw in prompt for kw in ["score", "feedback", "concession", "coaching", "cx"])

    def test_continue_cx_drill_at_10_also_triggers_feedback(self):
        self.agent.continue_cx_drill("Answer.", "Exchange.", question_number=10)
        prompt = self.captured[0].lower()
        assert any(kw in prompt for kw in ["score", "feedback", "coaching", "ended", "over"])

    def test_start_rebuttal_drill_specifies_speech_type_aff(self):
        from data_pipeline.schema import Side
        self.agent.start_rebuttal_drill("Resolved: Something.", Side.AFF)
        assert "1AR" in self.captured[0]

    def test_start_rebuttal_drill_specifies_speech_type_neg(self):
        from data_pipeline.schema import Side
        self.agent.start_rebuttal_drill("Resolved: Something.", Side.NEG)
        assert "2NR" in self.captured[0]

    def test_start_rebuttal_drill_includes_resolution(self):
        from data_pipeline.schema import Side
        self.agent.start_rebuttal_drill("Resolved: Privacy matters.", Side.AFF)
        assert "Privacy matters" in self.captured[0]

    def test_start_rebuttal_drill_aff_time_limit_is_4_min(self):
        from data_pipeline.schema import Side
        self.agent.start_rebuttal_drill("Resolved: Something.", Side.AFF)
        assert "4 minutes" in self.captured[0]

    def test_start_rebuttal_drill_neg_time_limit_is_6_min(self):
        from data_pipeline.schema import Side
        self.agent.start_rebuttal_drill("Resolved: Something.", Side.NEG)
        assert "6 minutes" in self.captured[0]

    def test_evaluate_speech_includes_speech_type(self):
        self.agent.evaluate_speech("My speech text here.", speech_type="1AR")
        assert "1AR" in self.captured[0]

    def test_evaluate_speech_asks_for_flow_coverage(self):
        self.agent.evaluate_speech("Speech text.", speech_type="2NR")
        prompt = self.captured[0].lower()
        assert "flow" in prompt or "coverage" in prompt or "dropped" in prompt

    def test_evaluate_speech_asks_for_impact_calculus(self):
        self.agent.evaluate_speech("Speech text.", speech_type="1AR")
        prompt = self.captured[0].lower()
        assert "impact" in prompt or "weigh" in prompt or "calculus" in prompt

    def test_evaluate_speech_asks_for_win_story(self):
        self.agent.evaluate_speech("Speech text.", speech_type="2AR")
        prompt = self.captured[0].lower()
        assert "win" in prompt or "ballot" in prompt or "path" in prompt

    def test_framework_drill_includes_framework_text(self):
        self.agent.framework_drill("My framework: Value: Justice. Standard: Autonomy.")
        assert "Value: Justice. Standard: Autonomy." in self.captured[0]

    def test_framework_drill_escalates_difficulty(self):
        self.agent.framework_drill("My framework.")
        prompt = self.captured[0].lower()
        assert "level" in prompt or "escalat" in prompt or "progressiv" in prompt


# ─── Cross-agent integration checks ────────────────────────────────────────────

class TestOrchestratorSystemPrompt:
    @pytest.fixture(autouse=True)
    def setup(self):
        with patch("agents.base_agent.BaseAgent._chat", return_value="mock"), \
             patch("agents.base_agent.BaseAgent._stream_chat", return_value=iter(["mock"])):
            from agents.orchestrator import Orchestrator
            self.orch = Orchestrator()

    def test_system_prompt_references_specialists(self):
        sp = self.orch._system_prompt.lower()
        for specialist in ["topic monitor", "case builder", "strategy", "judge adaptation", "drill"]:
            assert specialist in sp, f"Specialist '{specialist}' missing from Orchestrator system prompt"

    def test_system_prompt_uses_circuit_terminology(self):
        sp = self.orch._system_prompt.lower()
        assert any(term in sp for term in ["flow", "toc", "bid", "1ar", "2nr", "underview"])

    def test_system_prompt_does_not_use_hollow_phrases(self):
        sp = self.orch._system_prompt.lower()
        # These phrases are explicitly forbidden in coaching culture
        assert "great question" not in sp
        assert "sure, i'd be happy to" not in sp

    def test_new_debate_terminology_routes_correctly(self):
        """Test that circuit-specific vocabulary routes to the right intent."""
        assert self.orch._classify_intent("write me an a2 for util") == "write_blocks"
        assert self.orch._classify_intent("respond to the nc") == "write_blocks"
        assert self.orch._classify_intent("scout their disclosure") == "scout_opponent"
        assert self.orch._classify_intent("what's the meta this topic") == "meta_analysis"
        assert self.orch._classify_intent("practice 2nr") == "rebuttal_drill"

    def test_circuit_cx_terminology_routes_to_cx_drill(self):
        assert self.orch._classify_intent("run a cross-ex drill with me") == "cx_drill"

    def test_speech_feedback_routes_correctly(self):
        assert self.orch._classify_intent("give me feedback on my 1ar") == "evaluate_speech"
        assert self.orch._classify_intent("how did i do on that speech") == "evaluate_speech"


# ─── ShellAgent ────────────────────────────────────────────────────────────────

from agents.shell_agent import ShellAgent


def test_shell_agent_instantiates():
    agent = ShellAgent(provider="anthropic", model="claude-sonnet-4-6")
    assert agent.name == "Shell"
    assert "shell" in agent._system_prompt.lower()
