"""
Tests for data_pipeline/opencaselist_scraper.py — fuzzy search functionality.
Uses mock data — does NOT require API credentials or real network access.
"""

import json
import time
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from data_pipeline.opencaselist_scraper import OpenCaselistScraper


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _make_scraper() -> OpenCaselistScraper:
    """Create a scraper instance without credentials."""
    return OpenCaselistScraper(username="test", password="test")


def _make_team_index(caselist_slug: str, teams: list[dict]) -> dict:
    """Helper to build a team index dict in the expected format."""
    return {
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "caselist": caselist_slug,
        "teams": teams,
    }


# ─── search_debater — no index ────────────────────────────────────────────────

class TestSearchDebaterNoIndex:
    def test_search_debater_no_index(self, tmp_path, monkeypatch):
        """Returns [] gracefully when no index file exists."""
        import data_pipeline.opencaselist_scraper as ocs
        monkeypatch.setattr(ocs, "INDEX_PATH", tmp_path / "nonexistent_index.json")

        scraper = _make_scraper()
        result = scraper.search_debater("Smith")
        assert result == []


# ─── search_debater — exact match ────────────────────────────────────────────

class TestSearchDebaterExactMatch:
    def test_search_debater_exact_match(self, tmp_path, monkeypatch):
        """
        Create a mock team_index.json with 5 teams,
        call search_debater("Smith") and assert "Smith" team is in top result.
        """
        import data_pipeline.opencaselist_scraper as ocs

        teams = [
            {"debater": "Alice Johnson", "school": "Lincoln High", "school_slug": "lincoln", "team_slug": "johnson", "caselist_slug": "hsld25"},
            {"debater": "Bob Smith", "school": "Jefferson Academy", "school_slug": "jefferson", "team_slug": "smith", "caselist_slug": "hsld25"},
            {"debater": "Carol Davis", "school": "Madison Prep", "school_slug": "madison", "team_slug": "davis", "caselist_slug": "hsld25"},
            {"debater": "David Wilson", "school": "Roosevelt School", "school_slug": "roosevelt", "team_slug": "wilson", "caselist_slug": "hsld25"},
            {"debater": "Eva Martinez", "school": "Washington Academy", "school_slug": "washington", "team_slug": "martinez", "caselist_slug": "hsld25"},
        ]
        index = _make_team_index("hsld25", teams)
        index_path = tmp_path / "team_index.json"
        index_path.write_text(json.dumps(index))
        monkeypatch.setattr(ocs, "INDEX_PATH", index_path)

        scraper = _make_scraper()
        results = scraper.search_debater("Smith", caselist_slug="hsld25")
        assert len(results) >= 1
        top_debater = results[0]["debater"]
        assert "Smith" in top_debater


# ─── search_debater — fuzzy match ────────────────────────────────────────────

class TestSearchDebaterFuzzyMatch:
    def test_search_debater_fuzzy_match(self, tmp_path, monkeypatch):
        """Search 'Smth' (typo) and still find 'Smith' team."""
        import data_pipeline.opencaselist_scraper as ocs

        teams = [
            {"debater": "Bob Smith", "school": "Jefferson Academy", "school_slug": "jefferson", "team_slug": "smith", "caselist_slug": "hsld25"},
            {"debater": "Alice Johnson", "school": "Lincoln High", "school_slug": "lincoln", "team_slug": "johnson", "caselist_slug": "hsld25"},
            {"debater": "Carol Davis", "school": "Madison Prep", "school_slug": "madison", "team_slug": "davis", "caselist_slug": "hsld25"},
        ]
        index = _make_team_index("hsld25", teams)
        index_path = tmp_path / "team_index.json"
        index_path.write_text(json.dumps(index))
        monkeypatch.setattr(ocs, "INDEX_PATH", index_path)

        scraper = _make_scraper()
        results = scraper.search_debater("Smth", caselist_slug="hsld25")
        assert len(results) >= 1
        assert "Smith" in results[0]["debater"]


# ─── search_debater — school boost ───────────────────────────────────────────

class TestSearchDebaterSchoolBoost:
    def test_search_debater_school_boost(self, tmp_path, monkeypatch):
        """
        When school is provided and matches, that team scores higher than
        same name at different school.
        """
        import data_pipeline.opencaselist_scraper as ocs

        teams = [
            {
                "debater": "Alex Smith",
                "school": "Jefferson Academy",
                "school_slug": "jefferson",
                "team_slug": "smith_j",
                "caselist_slug": "hsld25",
            },
            {
                "debater": "Alex Smith",
                "school": "Lincoln High School",
                "school_slug": "lincoln",
                "team_slug": "smith_l",
                "caselist_slug": "hsld25",
            },
        ]
        index = _make_team_index("hsld25", teams)
        index_path = tmp_path / "team_index.json"
        index_path.write_text(json.dumps(index))
        monkeypatch.setattr(ocs, "INDEX_PATH", index_path)

        scraper = _make_scraper()
        results = scraper.search_debater("Alex Smith", school="Lincoln", caselist_slug="hsld25")
        assert len(results) >= 1
        # Lincoln High School should rank higher due to school boost
        assert results[0]["school"] == "Lincoln High School"


# ─── build_team_index — structure ────────────────────────────────────────────

class TestBuildTeamIndexStructure:
    def test_build_team_index_structure(self, tmp_path, monkeypatch):
        """
        Mock get_schools and get_teams to verify the index JSON structure
        has 'built_at', 'caselist', 'teams' keys.
        """
        import data_pipeline.opencaselist_scraper as ocs
        monkeypatch.setattr(ocs, "INDEX_PATH", tmp_path / "team_index.json")

        mock_schools = [
            {"name": "lincoln", "displayName": "Lincoln High"},
        ]
        mock_teams = [
            {
                "name": "smith",
                "display_name": "Smith",
                "debater1_first": "Bob",
                "debater1_last": "Smith",
            }
        ]

        scraper = _make_scraper()
        scraper.authenticated = True  # Bypass login

        with patch.object(scraper, "get_schools", return_value=mock_schools), \
             patch.object(scraper, "get_teams", return_value=mock_teams):
            index = scraper.build_team_index(caselist_slug="hsld25")

        assert "built_at" in index
        assert "caselist" in index
        assert "teams" in index
        assert index["caselist"] == "hsld25"
        assert len(index["teams"]) == 1
        assert index["teams"][0]["debater"] == "Bob Smith"
