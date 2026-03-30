"""
Document Parser — Converts debate documents (DOCX/PDF) to structured text.

Extracts debate-specific structure from documents:
- Taglines (bold text that introduces evidence)
- Citations (author, year, publication)
- Card text (the actual quoted evidence)
- Analytics (non-carded analytical arguments)
- Case structure (framework, contentions, underview)
"""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path
from typing import Optional

from rich.console import Console

from data_pipeline.schema import (
    Card, Case, Contention, Framework, Side, Block,
)

console = Console()


# ─── Text Extraction ─────────────────────────────────────────────────────────

def extract_text_from_docx(file_path: Path | str) -> str:
    """Extract text from a DOCX file, preserving paragraph structure."""
    try:
        from docx import Document
    except ImportError:
        console.print("[red]python-docx not installed. Run: pip install python-docx[/red]")
        return ""

    try:
        doc = Document(str(file_path))
        paragraphs = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                # Detect bold paragraphs (likely taglines)
                is_bold = any(
                    run.bold for run in para.runs if run.text.strip()
                )
                if is_bold:
                    paragraphs.append(f"**{text}**")
                else:
                    paragraphs.append(text)

        return "\n\n".join(paragraphs)
    except Exception as e:
        console.print(f"[red]Error parsing DOCX {file_path}: {e}[/red]")
        return ""


def extract_text_from_pdf(file_path: Path | str) -> str:
    """Extract text from a PDF file."""
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        console.print("[red]PyPDF2 not installed. Run: pip install PyPDF2[/red]")
        return ""

    try:
        reader = PdfReader(str(file_path))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text.strip())
        return "\n\n".join(pages)
    except Exception as e:
        console.print(f"[red]Error parsing PDF {file_path}: {e}[/red]")
        return ""


def extract_text(file_path: Path | str) -> str:
    """Extract text from any supported file format."""
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".docx":
        return extract_text_from_docx(path)
    elif suffix == ".pdf":
        return extract_text_from_pdf(path)
    elif suffix in (".txt", ".md", ".rtf"):
        try:
            return path.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            console.print(f"[red]Error reading {path}: {e}[/red]")
            return ""
    else:
        console.print(f"[yellow]Unsupported format: {suffix} ({path.name})[/yellow]")
        return ""


# ─── Debate Structure Detection ──────────────────────────────────────────────

# Regex patterns for debate document structure
CITE_PATTERN = re.compile(
    r"(?P<author>[A-Z][a-zA-Z'-]+(?:\s(?:et\s+al\.?|and\s+[A-Z][a-zA-Z'-]+))?)"
    r"\s*'?(?P<year>\d{2,4})"
    r"(?:\s*[-–—]\s*(?P<rest>.+))?",
    re.MULTILINE,
)

TAG_PATTERN = re.compile(
    r"^\*\*(.+?)\*\*$",  # Bold text (our marker from DOCX extraction)
    re.MULTILINE,
)

CONTENTION_PATTERN = re.compile(
    r"(?:Contention|C)\s*(\d+|[IVX]+)\s*[:\.]\s*(.+)",
    re.IGNORECASE,
)

FRAMEWORK_PATTERNS = [
    re.compile(r"(?:Value|V)\s*[:\.]\s*(.+)", re.IGNORECASE),
    re.compile(r"(?:Criterion|VC|Standard)\s*[:\.]\s*(.+)", re.IGNORECASE),
    re.compile(r"(?:Framework|FW)\s*[:\.]\s*(.+)", re.IGNORECASE),
]

OBSERVATION_PATTERN = re.compile(
    r"(?:Observation|OBS|Spike)\s*(\d+)?\s*[:\.]\s*(.+)",
    re.IGNORECASE,
)


def extract_cards(text: str) -> list[Card]:
    """
    Extract evidence cards from raw debate text.

    A card typically consists of:
    1. A tagline (bold, summarizing the claim)
    2. A citation (Author Year — Publication)
    3. Body text (the evidence itself)
    """
    cards = []
    paragraphs = text.split("\n\n")

    current_tag = ""
    current_cite = ""
    current_body_parts: list[str] = []

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        # Check if this is a tagline (bold)
        tag_match = TAG_PATTERN.match(para)
        if tag_match:
            # Save previous card if exists
            if current_tag and (current_cite or current_body_parts):
                cards.append(Card(
                    tag=current_tag,
                    cite=current_cite,
                    author=_extract_author(current_cite),
                    body="\n".join(current_body_parts),
                ))

            current_tag = tag_match.group(1).strip()
            current_cite = ""
            current_body_parts = []
            continue

        # Check if this is a citation line
        cite_match = CITE_PATTERN.match(para)
        if cite_match and current_tag and not current_cite:
            current_cite = para
            continue

        # Otherwise, it's body text
        if current_tag:
            current_body_parts.append(para)

    # Don't forget the last card
    if current_tag and (current_cite or current_body_parts):
        cards.append(Card(
            tag=current_tag,
            cite=current_cite,
            author=_extract_author(current_cite),
            body="\n".join(current_body_parts),
        ))

    return cards


def _extract_author(cite_text: str) -> str:
    """Extract 'Author Year' from a citation line."""
    match = CITE_PATTERN.match(cite_text)
    if match:
        author = match.group("author")
        year = match.group("year")
        return f"{author} {year}"
    return ""


def parse_case_structure(text: str, side: Side = Side.AFF) -> Case:
    """
    Parse a debate case document into structured Case model.

    Identifies framework (value/criterion), contentions, and underview.
    """
    lines = text.strip().split("\n")
    full_text = text

    # Extract framework
    framework = _detect_framework(text)

    # Extract contentions
    contentions = _detect_contentions(text)

    # Extract underview / observations
    underview = _detect_observations(text)

    # Extract all cards
    all_cards = extract_cards(text)

    # Distribute cards to contentions if possible
    if contentions and all_cards:
        contentions = _distribute_cards(contentions, all_cards, text)

    # Estimate speech time (~180 words per minute for LD)
    word_count = len(text.split())
    speech_time = int((word_count / 180) * 60)

    return Case(
        topic="",  # Will be filled by caller
        side=side,
        framework=framework,
        contentions=contentions,
        underview=underview,
        full_text=full_text,
        word_count=word_count,
        estimated_speech_time_seconds=speech_time,
    )


def _detect_framework(text: str) -> Optional[Framework]:
    """Detect value/criterion/framework from text."""
    value = None
    criterion = None

    for pattern in FRAMEWORK_PATTERNS:
        match = pattern.search(text)
        if match:
            content = match.group(1).strip()
            if "value" in pattern.pattern.lower() or "v" == pattern.pattern[4].lower():
                value = content
            elif any(kw in pattern.pattern.lower() for kw in ["criterion", "vc", "standard"]):
                criterion = content
            else:
                # Generic framework
                if not value:
                    value = content

    if value or criterion:
        return Framework(
            value=value,
            criterion=criterion,
            description=f"Value: {value or 'N/A'}, Criterion: {criterion or 'N/A'}",
        )
    return None


def _detect_contentions(text: str) -> list[Contention]:
    """Detect contentions from text."""
    contentions = []
    for match in CONTENTION_PATTERN.finditer(text):
        label = f"C{match.group(1)}"
        claim = match.group(2).strip()
        contentions.append(Contention(
            label=label,
            claim=claim,
        ))
    return contentions


def _detect_observations(text: str) -> list[str]:
    """Detect observations/spikes from text."""
    observations = []
    for match in OBSERVATION_PATTERN.finditer(text):
        obs_text = match.group(2).strip()
        observations.append(obs_text)
    return observations


def _distribute_cards(
    contentions: list[Contention],
    cards: list[Card],
    full_text: str,
) -> list[Contention]:
    """
    Assign cards to the contention they appear under in the document.

    Uses position-based matching: a card belongs to the contention
    that most recently appeared before it in the text.
    """
    if not contentions or not cards:
        return contentions

    # Find positions of contention headers in text
    contention_positions = []
    for c in contentions:
        pos = full_text.find(c.claim)
        contention_positions.append(pos if pos >= 0 else float("inf"))

    # Find positions of card tags in text
    for card in cards:
        card_pos = full_text.find(card.tag)
        if card_pos < 0:
            continue

        # Find which contention this card falls under
        best_contention_idx = -1
        for i, c_pos in enumerate(contention_positions):
            if c_pos <= card_pos:
                best_contention_idx = i

        if best_contention_idx >= 0:
            contentions[best_contention_idx].cards.append(card)

    return contentions


# ─── Block Parser ─────────────────────────────────────────────────────────────

def parse_blocks(text: str) -> list[Block]:
    """
    Parse a blocks/answers file into structured Block models.

    Block files typically have format:
        A2: [argument name]
        1. Response one
        2. Response two
        [card]
    """
    blocks = []
    current_target = ""
    current_responses: list[str] = []
    current_cards: list[Card] = []

    a2_pattern = re.compile(r"^(?:A2|AT|Ans(?:wers?)?\s*(?:to)?)\s*[:\.]\s*(.+)", re.IGNORECASE)
    numbered_pattern = re.compile(r"^\d+[\.\)]\s*(.+)")

    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue

        # Check for new block header
        a2_match = a2_pattern.match(line)
        if a2_match:
            # Save previous block
            if current_target:
                blocks.append(Block(
                    target_argument=current_target,
                    responses=current_responses,
                    cards=current_cards,
                ))

            current_target = a2_match.group(1).strip()
            current_responses = []
            current_cards = []
            continue

        # Check for numbered response
        num_match = numbered_pattern.match(line)
        if num_match and current_target:
            current_responses.append(num_match.group(1).strip())
            continue

        # Otherwise treat as card text or continuation
        if current_target and line.startswith("**"):
            # This might be a card tag
            tag = line.strip("*").strip()
            current_cards.append(Card(tag=tag, body=""))

    # Save last block
    if current_target:
        blocks.append(Block(
            target_argument=current_target,
            responses=current_responses,
            cards=current_cards,
        ))

    return blocks


# ─── Batch Processing ────────────────────────────────────────────────────────

def process_directory(
    input_dir: Path,
    output_dir: Path | None = None,
) -> dict[str, list]:
    """
    Process all debate documents in a directory.

    Returns dict with 'cases', 'cards', 'blocks' lists.
    """
    results = {"cases": [], "cards": [], "blocks": []}

    input_path = Path(input_dir)
    if not input_path.exists():
        console.print(f"[red]Directory not found: {input_path}[/red]")
        return results

    files = list(input_path.rglob("*"))
    supported = [f for f in files if f.suffix.lower() in (".docx", ".pdf", ".txt")]

    console.print(
        f"[cyan]Processing {len(supported)} files in {input_path}[/cyan]"
    )

    for file_path in supported:
        text = extract_text(file_path)
        if not text or len(text) < 50:
            continue

        # Detect if this is a blocks file
        if any(kw in file_path.stem.lower() for kw in ["block", "a2", "answer", "at "]):
            blocks = parse_blocks(text)
            results["blocks"].extend(blocks)
            console.print(f"  [yellow]Blocks:[/yellow] {file_path.name} → {len(blocks)} blocks")
        else:
            # Try to detect side from filename
            name_lower = file_path.stem.lower()
            side = Side.AFF if "aff" in name_lower else Side.NEG if "neg" in name_lower else Side.AFF

            case = parse_case_structure(text, side=side)
            results["cases"].append(case)

            cards = extract_cards(text)
            results["cards"].extend(cards)
            console.print(
                f"  [green]Case:[/green] {file_path.name} → "
                f"{len(case.contentions)} contentions, {len(cards)} cards"
            )

    console.print(
        f"\n[green]✓ Processed: {len(results['cases'])} cases, "
        f"{len(results['cards'])} cards, {len(results['blocks'])} blocks[/green]"
    )
    return results


# ─── CLI ──────────────────────────────────────────────────────────────────────

def main():
    import sys
    console.print(
        "\n[bold magenta]═══ LD Debate AI — Document Parser ═══[/bold magenta]\n"
    )

    if len(sys.argv) > 1:
        input_dir = Path(sys.argv[1])
    else:
        input_dir = Path("./data/raw")

    results = process_directory(input_dir)
    console.print(f"\nTotal: {sum(len(v) for v in results.values())} items parsed")


if __name__ == "__main__":
    main()
