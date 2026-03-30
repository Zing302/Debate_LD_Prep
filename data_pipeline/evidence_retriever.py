"""
Evidence Retriever — Queries the local evidence index for real debate cards.

Sources (in priority order):
1. Cites index built from scraped OpenCaselist data (data/raw/cites_index.json)
2. Parsed open-source case documents in data/raw/opencaselist/
3. Parsed camp evidence files from data/raw/openev/ (openev_cards_index.json)

Usage:
    from data_pipeline.evidence_retriever import (
        search_cites, build_cites_index,
        search_openev_cards, build_openev_index,
        search_all_evidence,
    )
    cards = search_all_evidence("ought to prioritize rehabilitation over retribution")
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from rich.console import Console

console = Console()

DATA_DIR = Path(os.getenv("RAW_DATA_DIR", "./data/raw"))
CITES_INDEX_PATH = DATA_DIR / "cites_index.json"
ALL_TEAMS_PATH = DATA_DIR / "opencaselist" / "all_teams.json"
OPENEV_DIR = DATA_DIR / "openev"
OPENEV_CARDS_INDEX_PATH = DATA_DIR / "openev_cards_index.json"

# Stop words to exclude from keyword scoring
_STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "that", "this", "it", "in", "on", "of", "to", "for", "and", "or",
    "not", "with", "as", "by", "at", "from", "have", "has", "had",
    "do", "does", "did", "will", "would", "could", "should", "may",
    "can", "which", "who", "they", "their", "we", "our", "i",
}


# ─── Index Building ───────────────────────────────────────────────────────────

def build_cites_index() -> int:
    """
    Build a flat cites index from scraped team data (all_teams.json).

    Extracts all disclosed cites into a single searchable JSON file.
    Returns the number of cites indexed.
    """
    if not ALL_TEAMS_PATH.exists():
        console.print(
            f"[yellow]No scraped data found at {ALL_TEAMS_PATH}.[/yellow]\n"
            "[dim]Run the scraper first: python -m data_pipeline.opencaselist_scraper[/dim]"
        )
        return 0

    with open(ALL_TEAMS_PATH) as f:
        teams = json.load(f)

    cites: list[dict] = []
    for team in teams:
        school = team.get("school", "")
        debater = team.get("debater_name", "")
        caselist = team.get("caselist_slug", "")

        for cite in team.get("cites", []):
            tag = cite.get("tag", "").strip()
            cite_text = cite.get("cite", "").strip()
            body = cite.get("body", "").strip()
            if not tag and not cite_text:
                continue
            cites.append({
                "tag": tag,
                "cite": cite_text,
                "body": body,
                "school": school,
                "debater": debater,
                "caselist": caselist,
                "source": "opencaselist",
            })

    CITES_INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CITES_INDEX_PATH, "w") as f:
        json.dump(cites, f, indent=2)

    console.print(f"[green]✓ Indexed {len(cites)} cites → {CITES_INDEX_PATH}[/green]")
    return len(cites)


def build_openev_index() -> int:
    """
    Build an evidence index from downloaded Open Evidence camp files.

    Walks all files under data/raw/openev/ recursively, extracts text from
    each .docx or .pdf file using document_parser.extract_text(), then extracts
    cards using document_parser.extract_cards(). Saves results to
    data/raw/openev_cards_index.json with fields:
        tag, cite, body, camp, year, filename, source

    Returns the count of cards indexed.
    """
    from data_pipeline.document_parser import extract_text, extract_cards

    if not OPENEV_DIR.exists():
        console.print(
            f"[yellow]No openev directory found at {OPENEV_DIR}.[/yellow]\n"
            "[dim]Run the downloader first: python -m data_pipeline.openev_downloader[/dim]"
        )
        return 0

    cards_index: list[dict] = []

    supported_suffixes = {".docx", ".pdf"}
    all_files = [
        p for p in OPENEV_DIR.rglob("*")
        if p.is_file() and p.suffix.lower() in supported_suffixes
    ]

    console.print(f"[cyan]Indexing {len(all_files)} openev files...[/cyan]")

    for file_path in all_files:
        # Infer camp and year from directory structure: openev/<year>/<camp>/<filename>
        parts = file_path.relative_to(OPENEV_DIR).parts
        year = parts[0] if len(parts) >= 2 else "unknown"
        camp = parts[1] if len(parts) >= 3 else "unknown"

        text = extract_text(file_path)
        if not text or len(text) < 50:
            continue

        cards = extract_cards(text)
        for card in cards:
            tag = (card.tag or "").strip()
            cite = (card.cite or "").strip()
            body = (card.body or "").strip()
            if not tag and not body:
                continue
            cards_index.append({
                "tag": tag,
                "cite": cite,
                "body": body,
                "camp": camp,
                "year": str(year),
                "filename": file_path.name,
                "source": "openev",
            })

    OPENEV_CARDS_INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OPENEV_CARDS_INDEX_PATH, "w") as f:
        json.dump(cards_index, f, indent=2)

    console.print(
        f"[green]✓ Indexed {len(cards_index)} openev cards → {OPENEV_CARDS_INDEX_PATH}[/green]"
    )
    return len(cards_index)


# ─── Search ───────────────────────────────────────────────────────────────────

def _keyword_score(text: str, keywords: list[str]) -> float:
    """Score a text against a list of keywords by hit ratio."""
    if not keywords:
        return 0.0
    text_lower = text.lower()
    hits = sum(1 for kw in keywords if kw in text_lower)
    return hits / len(keywords)


def search_cites(query: str, top_n: int = 10) -> list[dict]:
    """
    Search the local cites index for cards matching a query.

    Uses keyword overlap scoring. Returns empty list if the index
    hasn't been built yet (graceful degradation).
    """
    if not CITES_INDEX_PATH.exists():
        return []

    with open(CITES_INDEX_PATH) as f:
        cites = json.load(f)

    if not cites:
        return []

    keywords = [
        w for w in re.split(r"\W+", query.lower())
        if w and w not in _STOP_WORDS and len(w) > 2
    ]

    if not keywords:
        return cites[:top_n]

    scored = []
    for cite in cites:
        combined = (
            f"{cite.get('tag', '')} {cite.get('cite', '')} {cite.get('body', '')}"
        )
        score = _keyword_score(combined, keywords)
        if score > 0:
            scored.append((score, cite))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in scored[:top_n]]


def search_openev_cards(query: str, top_n: int = 8) -> list[dict]:
    """
    Search the openev cards index for camp evidence matching a query.

    Uses the same keyword overlap scoring as search_cites(). Returns an
    empty list if the index hasn't been built yet (graceful degradation).
    """
    if not OPENEV_CARDS_INDEX_PATH.exists():
        return []

    with open(OPENEV_CARDS_INDEX_PATH) as f:
        cards = json.load(f)

    if not cards:
        return []

    keywords = [
        w for w in re.split(r"\W+", query.lower())
        if w and w not in _STOP_WORDS and len(w) > 2
    ]

    if not keywords:
        return cards[:top_n]

    scored = []
    for card in cards:
        combined = (
            f"{card.get('tag', '')} {card.get('cite', '')} {card.get('body', '')}"
        )
        score = _keyword_score(combined, keywords)
        if score > 0:
            scored.append((score, card))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in scored[:top_n]]


def search_all_evidence(query: str, top_n: int = 10) -> list[dict]:
    """
    Search both the cites index and the openev cards index.

    Merges results from search_cites() and search_openev_cards(), deduplicates
    by tag (case-insensitive), and returns the top N results sorted by score.
    """
    keywords = [
        w for w in re.split(r"\W+", query.lower())
        if w and w not in _STOP_WORDS and len(w) > 2
    ]

    def _score(card: dict) -> float:
        if not keywords:
            return 0.0
        combined = f"{card.get('tag', '')} {card.get('cite', '')} {card.get('body', '')}"
        return _keyword_score(combined, keywords)

    # Gather candidates from both sources
    cite_results = search_cites(query, top_n=top_n * 2)
    openev_results = search_openev_cards(query, top_n=top_n * 2)

    # Merge and deduplicate by normalized tag
    seen_tags: set[str] = set()
    merged: list[dict] = []

    for card in cite_results + openev_results:
        tag_key = card.get("tag", "").strip().lower()
        if tag_key and tag_key in seen_tags:
            continue
        if tag_key:
            seen_tags.add(tag_key)
        merged.append(card)

    # Re-score combined list and sort
    scored = [(card, _score(card)) for card in merged]
    scored.sort(key=lambda x: x[1], reverse=True)

    return [card for card, _ in scored[:top_n]]


# ─── Formatting ───────────────────────────────────────────────────────────────

def format_cards_for_prompt(cards: list[dict], max_cards: int = 8) -> str:
    """
    Format a list of evidence cards as a string block for LLM injection.

    Handles cards from both opencaselist and openev sources, displaying a
    source field so the LLM knows the origin of each card.
    Returns an empty string if no cards are provided.
    """
    if not cards:
        return ""

    lines = [
        "REAL EVIDENCE FROM LOCAL EVIDENCE INDEX "
        "(use these as the foundation — cite the authors accurately):"
    ]
    for i, card in enumerate(cards[:max_cards], 1):
        tag = card.get("tag", "")
        cite = card.get("cite", "")
        body = card.get("body", "")
        source = card.get("source", "opencaselist")

        # Source-specific display fields
        if source == "openev":
            origin = f"Camp: {card.get('camp', 'unknown')} ({card.get('year', '')})"
        else:
            school = card.get("school", "")
            origin = f"Disclosed by: {school}" if school else ""

        lines.append(f"\n[Card {i}] [Source: {source}]")
        if tag:
            lines.append(f"Tagline: {tag}")
        if cite:
            lines.append(f"Citation: {cite[:300]}")
        if body:
            excerpt = body[:200] + "..." if len(body) > 200 else body
            lines.append(f"Text: {excerpt}")
        if origin:
            lines.append(f"({origin})")

    return "\n".join(lines)
