"""
Tests for data_pipeline/evidence_retriever.py
Uses mock data — does NOT require real index files.
"""

import json
import os
import pytest
from pathlib import Path
from unittest.mock import patch

from data_pipeline.evidence_retriever import (
    _keyword_score,
    search_cites,
    search_openev_cards,
    search_all_evidence,
    format_cards_for_prompt,
    build_cites_index,
    build_openev_index,
)


# ─── _keyword_score ───────────────────────────────────────────────────────────

class TestKeywordScore:
    def test_keyword_score_basic(self):
        """Should return > 0 when keyword is present."""
        score = _keyword_score("rehabilitation justice", ["rehabilitation"])
        assert score > 0

    def test_keyword_score_miss(self):
        """Should return 0 when keyword is absent."""
        score = _keyword_score("unrelated text", ["rehabilitation"])
        assert score == 0

    def test_keyword_score_multiple_keywords(self):
        """Hit ratio when multiple keywords provided."""
        score = _keyword_score("rehabilitation reduces recidivism", ["rehabilitation", "recidivism"])
        assert score == 1.0

    def test_keyword_score_partial_hit(self):
        score = _keyword_score("rehabilitation is good", ["rehabilitation", "recidivism"])
        assert 0 < score < 1.0

    def test_keyword_score_empty_keywords(self):
        """Empty keyword list should return 0."""
        score = _keyword_score("some text here", [])
        assert score == 0.0

    def test_keyword_score_case_insensitive(self):
        """Should match regardless of case."""
        score = _keyword_score("REHABILITATION is key", ["rehabilitation"])
        assert score > 0


# ─── search_cites (no index) ─────────────────────────────────────────────────

class TestSearchCitesNoIndex:
    def test_search_cites_no_index(self, tmp_path, monkeypatch):
        """Returns [] gracefully when cites index doesn't exist."""
        import data_pipeline.evidence_retriever as er
        monkeypatch.setattr(er, "CITES_INDEX_PATH", tmp_path / "nonexistent_cites.json")
        result = search_cites("rehabilitation justice")
        assert result == []


# ─── search_openev_cards (no index) ──────────────────────────────────────────

class TestSearchOpenEvNoIndex:
    def test_search_openev_no_index(self, tmp_path, monkeypatch):
        """Returns [] gracefully when openev index doesn't exist."""
        import data_pipeline.evidence_retriever as er
        monkeypatch.setattr(er, "OPENEV_CARDS_INDEX_PATH", tmp_path / "nonexistent_openev.json")
        result = search_openev_cards("rehabilitation justice")
        assert result == []


# ─── search_all_evidence (no index) ──────────────────────────────────────────

class TestSearchAllEvidenceNoIndex:
    def test_search_all_evidence_no_index(self, tmp_path, monkeypatch):
        """Returns [] gracefully when neither index exists."""
        import data_pipeline.evidence_retriever as er
        monkeypatch.setattr(er, "CITES_INDEX_PATH", tmp_path / "nonexistent_cites.json")
        monkeypatch.setattr(er, "OPENEV_CARDS_INDEX_PATH", tmp_path / "nonexistent_openev.json")
        result = search_all_evidence("rehabilitation justice")
        assert result == []


# ─── format_cards_for_prompt ─────────────────────────────────────────────────

class TestFormatCardsForPrompt:
    def test_format_cards_empty(self):
        """Empty list returns empty string."""
        result = format_cards_for_prompt([])
        assert result == ""

    def test_format_cards_opencaselist(self):
        """Card from opencaselist should include Tagline and Citation in output."""
        card = {
            "tag": "Rehabilitation reduces recidivism",
            "cite": "Smith '24 — Journal of Criminal Justice",
            "body": "Studies show rehabilitation programs...",
            "source": "opencaselist",
            "school": "Lincoln High",
        }
        result = format_cards_for_prompt([card])
        assert "Tagline" in result
        assert "Citation" in result
        assert "Rehabilitation reduces recidivism" in result
        assert "Smith '24" in result

    def test_format_cards_openev(self):
        """Card from openev should include 'Camp:' in output."""
        card = {
            "tag": "Neg evidence on retribution",
            "cite": "Jones '23 — Journal",
            "body": "Retributive justice serves important functions...",
            "source": "openev",
            "camp": "NSD",
            "year": "2023",
        }
        result = format_cards_for_prompt([card])
        assert "Camp:" in result

    def test_format_cards_truncates_body(self):
        """Body text longer than 200 chars gets truncated with ellipsis."""
        card = {
            "tag": "Long body card",
            "cite": "Author '24",
            "body": "x" * 300,
            "source": "opencaselist",
        }
        result = format_cards_for_prompt([card])
        assert "..." in result

    def test_format_cards_respects_max_cards(self):
        """max_cards limits how many cards are included."""
        cards = [
            {"tag": f"Tag {i}", "cite": "", "body": "", "source": "opencaselist"}
            for i in range(10)
        ]
        result = format_cards_for_prompt(cards, max_cards=3)
        # Only 3 cards should appear
        assert result.count("[Card ") == 3


# ─── build_cites_index (no data) ─────────────────────────────────────────────

class TestBuildCitesIndexNoData:
    def test_build_cites_index_no_data(self, tmp_path, monkeypatch):
        """Returns 0 when all_teams.json doesn't exist."""
        import data_pipeline.evidence_retriever as er
        monkeypatch.setattr(er, "ALL_TEAMS_PATH", tmp_path / "nonexistent" / "all_teams.json")
        result = build_cites_index()
        assert result == 0


# ─── build_openev_index (no dir) ─────────────────────────────────────────────

class TestBuildOpenEvIndexNoDir:
    def test_build_openev_index_no_dir(self, tmp_path, monkeypatch):
        """Returns 0 when openev directory doesn't exist."""
        import data_pipeline.evidence_retriever as er
        monkeypatch.setattr(er, "OPENEV_DIR", tmp_path / "nonexistent_openev")
        result = build_openev_index()
        assert result == 0


# ─── search_cites with mock index ────────────────────────────────────────────

class TestSearchCitesWithMockIndex:
    def test_search_all_evidence_with_mock_index(self, tmp_path, monkeypatch):
        """
        Write a temp cites_index.json with 3 cards, call search_cites()
        with a matching query, assert top result matches.
        """
        import data_pipeline.evidence_retriever as er

        mock_cards = [
            {
                "tag": "Rehabilitation reduces recidivism significantly",
                "cite": "Smith '24 — Journal of Criminal Justice",
                "body": "Studies show rehabilitation programs reduce reoffending rates.",
                "school": "Lincoln High",
                "debater": "Alice",
                "caselist": "hsld25",
                "source": "opencaselist",
            },
            {
                "tag": "Retribution fails to deter crime",
                "cite": "Jones '23 — Criminology Review",
                "body": "Punitive approaches do not reduce crime rates.",
                "school": "Jefferson Academy",
                "debater": "Bob",
                "caselist": "hsld25",
                "source": "opencaselist",
            },
            {
                "tag": "Restorative justice heals communities",
                "cite": "Davis '22 — Social Justice Quarterly",
                "body": "Restorative practices restore social bonds.",
                "school": "Madison Prep",
                "debater": "Carol",
                "caselist": "hsld25",
                "source": "opencaselist",
            },
        ]

        index_path = tmp_path / "cites_index.json"
        index_path.write_text(json.dumps(mock_cards))

        monkeypatch.setattr(er, "CITES_INDEX_PATH", index_path)

        results = search_cites("rehabilitation recidivism", top_n=5)
        assert len(results) >= 1
        # Top result should be the rehabilitation card
        top_result = results[0]
        assert "rehabilitation" in top_result["tag"].lower() or "rehabilitation" in top_result["body"].lower()
