"""
Tests for agents/orchestrator.py — intent classification.
LLM calls are mocked; no real API calls are made.
"""

import pytest
from unittest.mock import patch, MagicMock


def _make_orchestrator():
    """
    Create an Orchestrator with mocked LLM calls so no real API is called.
    We patch BaseAgent._chat and BaseAgent._stream_chat before importing.
    """
    from agents.orchestrator import Orchestrator
    with patch("agents.base_agent.BaseAgent._chat", return_value="mock response"), \
         patch("agents.base_agent.BaseAgent._stream_chat", return_value=iter(["mock"])):
        orch = Orchestrator()
    return orch


class TestClassifyIntent:
    """Test _classify_intent() routing logic for all 9+ intents."""

    @pytest.fixture(autouse=True)
    def orchestrator(self):
        self.orch = _make_orchestrator()

    # ── build_index ──────────────────────────────────────────────────────────

    def test_build_index(self):
        assert self.orch._classify_intent("build index") == "build_index"

    def test_rebuild_index(self):
        assert self.orch._classify_intent("rebuild index") == "build_index"

    def test_index_opponents(self):
        assert self.orch._classify_intent("index opponents") == "build_index"

    # ── topic_analysis ───────────────────────────────────────────────────────

    def test_analyze_this_topic(self):
        assert self.orch._classify_intent("analyze this topic") == "topic_analysis"

    def test_analyze_topic(self):
        assert self.orch._classify_intent("analyze topic about justice") == "topic_analysis"

    def test_topic_analysis_keyword(self):
        assert self.orch._classify_intent("topic analysis please") == "topic_analysis"

    # ── build_case ───────────────────────────────────────────────────────────

    def test_build_aff_case(self):
        assert self.orch._classify_intent("build me an aff case") == "build_case"

    def test_write_neg_case(self):
        assert self.orch._classify_intent("write a neg case") == "build_case"

    def test_create_constructive(self):
        assert self.orch._classify_intent("create a constructive for me") == "build_case"

    def test_draft_ac(self):
        assert self.orch._classify_intent("draft an AC") == "build_case"

    # ── write_blocks ─────────────────────────────────────────────────────────

    def test_write_blocks_for_util(self):
        assert self.orch._classify_intent("write blocks for util") == "write_blocks"

    def test_block_keyword(self):
        assert self.orch._classify_intent("I need a block against this argument") == "write_blocks"

    def test_a2_keyword(self):
        assert self.orch._classify_intent("a2 Kant's categorical imperative") == "write_blocks"

    # ── scout_opponent ───────────────────────────────────────────────────────

    def test_scout_johnson(self):
        assert self.orch._classify_intent("scout Johnson") == "scout_opponent"

    def test_scout_with_school(self):
        assert self.orch._classify_intent("scout Alex Smith from Lincoln High") == "scout_opponent"

    def test_research_opponent(self):
        assert self.orch._classify_intent("research opponent from that school") == "scout_opponent"

    # ── meta_analysis ────────────────────────────────────────────────────────

    def test_whats_the_meta(self):
        assert self.orch._classify_intent("what's the meta right now") == "meta_analysis"

    def test_trending_args(self):
        assert self.orch._classify_intent("what's trending in the circuit") == "meta_analysis"

    # ── strategy_advice ──────────────────────────────────────────────────────

    def test_what_strategy_should_i_run(self):
        assert self.orch._classify_intent("what strategy should I run") == "strategy_advice"

    def test_recommend_strategy(self):
        assert self.orch._classify_intent("recommend a strategy for me") == "strategy_advice"

    def test_strategic_advice(self):
        assert self.orch._classify_intent("give me strategic advice") == "strategy_advice"

    # ── judge_paradigm ───────────────────────────────────────────────────────

    def test_my_judge_is_lay(self):
        assert self.orch._classify_intent("my judge is lay") == "judge_paradigm"

    def test_judge_keyword(self):
        assert self.orch._classify_intent("my judge prefers traditional debate") == "judge_paradigm"

    def test_paradigm_keyword(self):
        assert self.orch._classify_intent("here is the paradigm for my judge") == "judge_paradigm"

    # ── adapt_case ───────────────────────────────────────────────────────────

    def test_adapt_my_case_for_lay_judge(self):
        assert self.orch._classify_intent("adapt my case for a lay judge") == "adapt_case"

    def test_rewrite_for_flow(self):
        assert self.orch._classify_intent("rewrite for a flow judge") == "adapt_case"

    def test_modify_for_traditional(self):
        assert self.orch._classify_intent("modify for traditional judge") == "adapt_case"

    # ── cx_drill ─────────────────────────────────────────────────────────────

    def test_practice_cx(self):
        assert self.orch._classify_intent("practice CX") == "cx_drill"

    def test_cross_exam(self):
        assert self.orch._classify_intent("let's do cross exam") == "cx_drill"

    def test_cross_ex(self):
        assert self.orch._classify_intent("run cross-ex practice") == "cx_drill"

    # ── rebuttal_drill ───────────────────────────────────────────────────────

    def test_rebuttal_drill(self):
        assert self.orch._classify_intent("rebuttal drill") == "rebuttal_drill"

    def test_practice_1ar(self):
        assert self.orch._classify_intent("I want to practice 1ar") == "rebuttal_drill"

    def test_drill_keyword(self):
        assert self.orch._classify_intent("let's do a drill") == "rebuttal_drill"

    # ── evaluate_speech ──────────────────────────────────────────────────────

    def test_evaluate_my_speech(self):
        assert self.orch._classify_intent("evaluate my speech") == "evaluate_speech"

    def test_feedback_keyword(self):
        assert self.orch._classify_intent("give me feedback on this") == "evaluate_speech"

    def test_rate_my(self):
        assert self.orch._classify_intent("rate my 1nc") == "evaluate_speech"

    # ── set_topic ────────────────────────────────────────────────────────────

    def test_set_topic(self):
        assert self.orch._classify_intent("set topic resolved that...") == "set_topic"

    def test_my_topic_is(self):
        assert self.orch._classify_intent("my topic is the current resolution") == "set_topic"

    def test_the_resolution_is(self):
        assert self.orch._classify_intent("the resolution is that governments ought to...") == "set_topic"

    # ── general fallback ─────────────────────────────────────────────────────

    def test_general_fallback(self):
        """Unrecognized input should fall through to 'general'."""
        assert self.orch._classify_intent("hello how are you") == "general"
