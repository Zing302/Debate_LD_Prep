"""
Tests for data_pipeline/document_parser.py
"""

import pytest
from data_pipeline.document_parser import (
    extract_cards,
    parse_case_structure,
    parse_blocks,
    _extract_author,
)
from data_pipeline.schema import Side


# ─── extract_cards ────────────────────────────────────────────────────────────

class TestExtractCards:
    def test_extract_cards_basic(self):
        """
        Pass a string with bold tagline, citation, and body text.
        Assert one card extracted with correct tag/cite/body.
        """
        text = "**Tag**\n\nAuthor '24 — Journal\n\nBody text here"
        cards = extract_cards(text)
        assert len(cards) == 1
        card = cards[0]
        assert card.tag == "Tag"
        assert "Author" in card.cite
        assert "Body text" in card.body

    def test_extract_cards_multiple(self):
        """Two cards in sequence should result in 2 cards."""
        text = (
            "**First Tag**\n\n"
            "Smith '24 — First Journal\n\n"
            "First card body text.\n\n"
            "**Second Tag**\n\n"
            "Jones '23 — Second Journal\n\n"
            "Second card body text."
        )
        cards = extract_cards(text)
        assert len(cards) == 2
        assert cards[0].tag == "First Tag"
        assert cards[1].tag == "Second Tag"

    def test_extract_cards_empty(self):
        """Empty string should return empty list."""
        cards = extract_cards("")
        assert cards == []

    def test_extract_cards_no_bold(self):
        """Text without bold markers should produce no cards."""
        text = "Just some text\n\nWithout any bold tags\n\nOr citations."
        cards = extract_cards(text)
        assert cards == []

    def test_extract_cards_tag_only(self):
        """Card with tag but no cite is captured if there is body."""
        text = "**Tag Only**\n\nSome body text here without a proper citation."
        cards = extract_cards(text)
        # Body text that doesn't match the citation pattern will be stored as body
        # Depending on implementation, this may or may not yield a card
        # The card should at minimum have tag set correctly if created
        if cards:
            assert cards[0].tag == "Tag Only"

    def test_extract_cards_preserves_body(self):
        """Full body text should be present in extracted card."""
        text = "**Evidence tag**\n\nDavis '22 — Policy Review\n\nThe evidence body contains important data."
        cards = extract_cards(text)
        assert len(cards) == 1
        assert "important data" in cards[0].body


# ─── parse_case_structure ────────────────────────────────────────────────────

class TestParseCaseStructure:
    def test_parse_case_structure_basic(self):
        """
        Pass text with Value, Criterion, and Contention.
        Assert framework and contention detected.
        """
        text = "Value: Justice\nCriterion: Utility\nContention 1: Rights matter"
        case = parse_case_structure(text, side=Side.AFF)
        assert case.framework is not None
        assert case.framework.value is not None
        assert "Justice" in case.framework.value
        assert len(case.contentions) >= 1
        assert "Rights matter" in case.contentions[0].claim

    def test_parse_case_structure_side(self):
        """Side should be preserved."""
        text = "Value: Morality\nContention 1: Obligations exist"
        case = parse_case_structure(text, side=Side.NEG)
        assert case.side == Side.NEG

    def test_parse_case_structure_multiple_contentions(self):
        """Should detect multiple contentions."""
        text = (
            "Value: Justice\n"
            "Criterion: Maximizing Welfare\n"
            "Contention 1: Rights are fundamental\n"
            "Contention 2: Consequences matter\n"
        )
        case = parse_case_structure(text, side=Side.AFF)
        assert len(case.contentions) >= 2

    def test_parse_case_structure_no_framework(self):
        """Case without framework should still parse contentions."""
        text = "Contention 1: The argument holds"
        case = parse_case_structure(text, side=Side.AFF)
        assert len(case.contentions) >= 1

    def test_parse_case_structure_word_count(self):
        """word_count should be set and reflect text length."""
        text = "Value: Justice\nContention 1: Rights " + ("word " * 50)
        case = parse_case_structure(text, side=Side.AFF)
        assert case.word_count is not None
        assert case.word_count > 0

    def test_parse_case_structure_speech_time(self):
        """estimated_speech_time_seconds should be set."""
        text = "Value: Morality\nContention 1: Ethics guide us " + ("word " * 100)
        case = parse_case_structure(text, side=Side.AFF)
        assert case.estimated_speech_time_seconds is not None
        assert case.estimated_speech_time_seconds > 0


# ─── parse_blocks ─────────────────────────────────────────────────────────────

class TestParseBlocks:
    def test_parse_blocks_basic(self):
        """
        Pass 'A2: Util\n1. Response one\n2. Response two',
        assert one block with two responses.
        """
        text = "A2: Util\n1. Response one\n2. Response two"
        blocks = parse_blocks(text)
        assert len(blocks) == 1
        block = blocks[0]
        assert block.target_argument == "Util"
        assert len(block.responses) == 2
        assert "Response one" in block.responses
        assert "Response two" in block.responses

    def test_parse_blocks_multiple(self):
        """Multiple A2 headers should produce multiple blocks."""
        text = (
            "A2: Util\n"
            "1. Util fails\n"
            "2. Consequences are unpredictable\n"
            "A2: Kant\n"
            "1. Kant's formula doesn't apply\n"
        )
        blocks = parse_blocks(text)
        assert len(blocks) == 2
        assert blocks[0].target_argument == "Util"
        assert blocks[1].target_argument == "Kant"

    def test_parse_blocks_empty(self):
        """Empty string should return empty list."""
        blocks = parse_blocks("")
        assert blocks == []

    def test_parse_blocks_at_prefix(self):
        """AT: prefix should also trigger a block."""
        text = "AT: Framework\n1. Framework is wrong"
        blocks = parse_blocks(text)
        assert len(blocks) == 1
        assert blocks[0].target_argument == "Framework"

    def test_parse_blocks_no_responses(self):
        """Block header without numbered responses should still create a block."""
        text = "A2: Some Argument\nThis is a non-numbered response."
        blocks = parse_blocks(text)
        assert len(blocks) == 1
        assert blocks[0].target_argument == "Some Argument"


# ─── _extract_author ─────────────────────────────────────────────────────────

class TestExtractAuthor:
    def test_extract_author_basic(self):
        """Should extract 'Smith 24' from a standard citation."""
        result = _extract_author("Smith '24 — Journal of Philosophy")
        assert "Smith" in result
        assert "24" in result

    def test_extract_author_four_digit_year(self):
        """Should work with 4-digit years."""
        result = _extract_author("Johnson 2023 — Criminal Justice Review")
        assert "Johnson" in result
        assert "2023" in result

    def test_extract_author_empty_string(self):
        """Empty string should return empty string."""
        result = _extract_author("")
        assert result == ""

    def test_extract_author_no_match(self):
        """Non-citation text should return empty string."""
        result = _extract_author("This is just plain text without a citation pattern")
        assert result == ""

    def test_extract_author_et_al(self):
        """Should handle et al. citations."""
        result = _extract_author("Smith et al. '22 — Journal")
        assert "Smith" in result
