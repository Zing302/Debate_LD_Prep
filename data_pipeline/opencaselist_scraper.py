"""
OpenCaselist API Scraper — Collects all HSLD cases, rounds, and cites.

Usage:
    python -m data_pipeline.opencaselist_scraper

Requires TABROOM_USERNAME and TABROOM_PASSWORD in .env

API Docs: https://api.opencaselist.com/v1/docs
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Optional

import requests
from dotenv import load_dotenv
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from data_pipeline.schema import Card, Round, TeamRecord

load_dotenv()
console = Console()

# ─── Configuration ────────────────────────────────────────────────────────────

API_BASE = "https://api.opencaselist.com/v1"
DATA_DIR = Path(os.getenv("RAW_DATA_DIR", "./data/raw"))
HSLD_PREFIXES = ("hsld",)  # caselist slug prefixes to target
INDEX_PATH = DATA_DIR / "team_index.json"

# Rate limiting
REQUEST_DELAY = 0.3          # seconds between requests
MAX_RETRIES = 3
BACKOFF_FACTOR = 2.0


class OpenCaselistScraper:
    """Scrapes the OpenCaselist API for all HSLD disclosure data."""

    def __init__(self, username: str | None = None, password: str | None = None):
        self.session = requests.Session()
        self.username = username or os.getenv("TABROOM_USERNAME", "")
        self.password = password or os.getenv("TABROOM_PASSWORD", "")
        self.authenticated = False
        self.stats = {
            "caselists": 0,
            "schools": 0,
            "teams": 0,
            "rounds": 0,
            "cites": 0,
            "files_downloaded": 0,
            "errors": 0,
        }

    # ─── HTTP helpers ─────────────────────────────────────────────────────

    def _request(
        self,
        method: str,
        path: str,
        retries: int = MAX_RETRIES,
        **kwargs,
    ) -> Optional[Any]:
        """Make an API request with retries and rate limiting."""
        url = f"{API_BASE}{path}"
        delay = REQUEST_DELAY

        for attempt in range(retries):
            try:
                time.sleep(delay)
                resp = self.session.request(method, url, **kwargs)

                if resp.status_code == 200:
                    return resp.json()
                elif resp.status_code == 201:
                    return resp.json()
                elif resp.status_code == 401:
                    console.print(
                        "[red]Authentication failed.[/red] "
                        "Check TABROOM_USERNAME/TABROOM_PASSWORD in .env"
                    )
                    return None
                elif resp.status_code == 429:
                    # Rate limited — exponential backoff
                    delay *= BACKOFF_FACTOR
                    console.print(
                        f"[yellow]Rate limited. Retrying in {delay:.1f}s...[/yellow]"
                    )
                    continue
                else:
                    console.print(
                        f"[yellow]HTTP {resp.status_code} on {path} "
                        f"(attempt {attempt + 1}/{retries})[/yellow]"
                    )
                    delay *= BACKOFF_FACTOR

            except requests.RequestException as e:
                console.print(f"[red]Request error: {e}[/red]")
                delay *= BACKOFF_FACTOR
                self.stats["errors"] += 1

        console.print(f"[red]Failed after {retries} attempts: {path}[/red]")
        self.stats["errors"] += 1
        return None

    def _get(self, path: str, **kwargs) -> Optional[Any]:
        return self._request("GET", path, **kwargs)

    def _post(self, path: str, **kwargs) -> Optional[Any]:
        return self._request("POST", path, **kwargs)

    # ─── Authentication ───────────────────────────────────────────────────

    def login(self) -> bool:
        """Authenticate with Tabroom credentials."""
        if not self.username or not self.password:
            console.print(
                "[red]Missing credentials![/red] "
                "Set TABROOM_USERNAME and TABROOM_PASSWORD in .env"
            )
            return False

        console.print(f"[cyan]Logging in as {self.username}...[/cyan]")
        result = self._post("/login", json={
            "username": self.username,
            "password": self.password,
        })

        if result is not None:
            self.authenticated = True
            console.print("[green]✓ Authenticated successfully[/green]")
            return True

        console.print("[red]✗ Login failed[/red]")
        return False

    # ─── Caselist Discovery ───────────────────────────────────────────────

    def get_hsld_caselists(self, include_archived: bool = True) -> list[dict]:
        """Fetch all HSLD caselists (current + archived)."""
        console.print("[cyan]Fetching caselist index...[/cyan]")

        params = {}
        if include_archived:
            params["archived"] = "true"

        caselists = self._get("/caselists", params=params)
        if not caselists:
            return []

        # Filter to HSLD caselists only (API uses 'name' not 'slug')
        hsld = [
            cl for cl in caselists
            if cl.get("event") == "ld" and cl.get("level") == "hs"
        ]

        console.print(
            f"[green]Found {len(hsld)} HSLD caselists "
            f"(out of {len(caselists)} total)[/green]"
        )
        self.stats["caselists"] = len(hsld)
        return hsld

    # ─── School / Team / Round Traversal ──────────────────────────────────

    def get_schools(self, caselist_slug: str) -> list[dict]:
        """Fetch all schools in a caselist."""
        schools = self._get(f"/caselists/{caselist_slug}/schools")
        if schools:
            self.stats["schools"] += len(schools)
        return schools or []

    def get_teams(self, caselist_slug: str, school_slug: str) -> list[dict]:
        """Fetch all teams in a school."""
        teams = self._get(
            f"/caselists/{caselist_slug}/schools/{school_slug}/teams"
        )
        if teams:
            self.stats["teams"] += len(teams)
        return teams or []

    def get_rounds(
        self,
        caselist_slug: str,
        school_slug: str,
        team_slug: str,
        side: str | None = None,
    ) -> list[dict]:
        """Fetch all rounds for a team."""
        params = {}
        if side:
            params["side"] = side

        rounds = self._get(
            f"/caselists/{caselist_slug}/schools/{school_slug}"
            f"/teams/{team_slug}/rounds",
            params=params,
        )
        if rounds:
            self.stats["rounds"] += len(rounds)
        return rounds or []

    def get_cites(
        self,
        caselist_slug: str,
        school_slug: str,
        team_slug: str,
        side: str | None = None,
    ) -> list[dict]:
        """Fetch all cites (evidence citations) for a team."""
        params = {}
        if side:
            params["side"] = side

        cites = self._get(
            f"/caselists/{caselist_slug}/schools/{school_slug}"
            f"/teams/{team_slug}/cites",
            params=params,
        )
        if cites:
            self.stats["cites"] += len(cites)
        return cites or []

    # ─── Bulk Downloads ───────────────────────────────────────────────────

    def get_bulk_downloads(self, caselist_slug: str) -> list[dict]:
        """Get available bulk download files for a caselist."""
        return self._get(f"/caselists/{caselist_slug}/downloads") or []

    def download_file(self, file_path: str, output_dir: Path) -> Optional[Path]:
        """Download a single file from the API."""
        url = f"{API_BASE}/download"
        try:
            time.sleep(REQUEST_DELAY)
            resp = self.session.get(url, params={"path": file_path}, stream=True)
            if resp.status_code != 200:
                return None

            # Determine filename from path
            filename = Path(file_path).name
            output_path = output_dir / filename
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)

            self.stats["files_downloaded"] += 1
            return output_path

        except Exception as e:
            console.print(f"[red]Download error for {file_path}: {e}[/red]")
            self.stats["errors"] += 1
            return None

    # ─── Full Scrape ──────────────────────────────────────────────────────

    def scrape_team(
        self,
        caselist_slug: str,
        school_slug: str,
        school_name: str,
        team_data: dict,
    ) -> Optional[TeamRecord]:
        """Scrape all data for a single team."""
        team_slug = team_data.get("name", "")
        team_display = team_data.get("display_name", team_slug)

        # Fetch rounds
        raw_rounds = self.get_rounds(caselist_slug, school_slug, team_slug)
        rounds = []
        for r in raw_rounds:
            # Download open-source documents if available
            opensource_url = r.get("opensource")
            if opensource_url:
                out_dir = (
                    DATA_DIR / "opencaselist" / caselist_slug
                    / school_slug / team_slug
                )
                self.download_file(opensource_url, out_dir)

            side_raw = r.get("side", "A")
            side_val = "Neg" if side_raw in ("N", "Neg") else "Aff"
            rounds.append(Round(
                round_id=r.get("round_id"),
                tournament=r.get("tournament", "Unknown"),
                round_name=r.get("round", ""),
                side=side_val,
                opponent=r.get("opponent"),
                judge=r.get("judge"),
                opensource_url=opensource_url,
                report=r.get("report"),
            ))

        # Fetch cites
        raw_cites = self.get_cites(caselist_slug, school_slug, team_slug)
        # Attach cites to their corresponding rounds
        cite_cards = []
        for c in raw_cites:
            cite_cards.append(Card(
                cite_id=c.get("cite_id"),
                tag=c.get("title", ""),
                cite=c.get("cites", ""),
                body="",
            ))

        debater_name = " ".join(filter(None, [
            team_data.get("debater1_first", ""),
            team_data.get("debater1_last", ""),
        ])) or team_display

        return TeamRecord(
            team_id=team_data.get("team_id"),
            school=school_name,
            debater_name=debater_name,
            caselist_slug=caselist_slug,
            rounds=rounds,
            cites=cite_cards,
        )

    def scrape_all(
        self,
        max_caselists: int | None = None,
        max_schools_per_caselist: int | None = None,
        caselist_filter: str | None = None,
    ) -> list[TeamRecord]:
        """
        Full scrape of all HSLD caselists.

        Args:
            max_caselists: Limit number of caselists (for testing)
            max_schools_per_caselist: Limit schools per caselist (for testing)
            caselist_filter: Only scrape this specific caselist slug (e.g. 'hsld25')
        """
        if not self.authenticated:
            if not self.login():
                return []

        caselists = self.get_hsld_caselists()
        if caselist_filter:
            caselists = [cl for cl in caselists if cl.get("name") == caselist_filter]
        if max_caselists:
            caselists = caselists[:max_caselists]

        all_teams: list[TeamRecord] = []

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console,
        ) as progress:
            cl_task = progress.add_task(
                "Scraping caselists", total=len(caselists)
            )

            for cl in caselists:
                slug = cl.get("name", "")  # API uses 'name' as the slug
                display_name = cl.get("display_name", slug)
                year = cl.get("year", "")
                progress.update(
                    cl_task, description=f"Caselist: {display_name} ({year})"
                )

                schools = self.get_schools(slug)
                if max_schools_per_caselist:
                    schools = schools[:max_schools_per_caselist]

                school_task = progress.add_task(
                    f"  Schools in {slug}", total=len(schools)
                )

                for school in schools:
                    school_slug = school.get("name", "")
                    school_name = school.get("display_name", school_slug)
                    progress.update(
                        school_task, description=f"  School: {school_name}"
                    )

                    teams = self.get_teams(slug, school_slug)
                    for team in teams:
                        record = self.scrape_team(
                            slug, school_slug, school_name, team
                        )
                        if record and record.rounds:
                            all_teams.append(record)

                    progress.advance(school_task)

                progress.advance(cl_task)

        return all_teams

    # ─── Team Index (for fast opponent search) ────────────────────────────

    def build_team_index(self, caselist_slug: str = "hsld25") -> dict:
        """
        Build a local search index of all debaters in a caselist.
        Saves to data/raw/team_index.json so future searches are instant.
        """
        if not self.authenticated:
            if not self.login():
                return {}

        console.print(f"[cyan]Building team index for {caselist_slug}...[/cyan]")
        schools = self.get_schools(caselist_slug)

        index: dict = {
            "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "caselist": caselist_slug,
            "teams": [],
        }

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console,
        ) as progress:
            task = progress.add_task("Indexing schools", total=len(schools))
            for school in schools:
                school_slug = school.get("name", "")
                school_name = school.get("displayName", school_slug)
                progress.update(task, description=f"Indexing: {school_name}")

                teams = self.get_teams(caselist_slug, school_slug)
                for team in teams:
                    debater = " ".join(filter(None, [
                        team.get("debater1_first", ""),
                        team.get("debater1_last", ""),
                    ])) or team.get("display_name", "")

                    index["teams"].append({
                        "debater": debater,
                        "school": school_name,
                        "school_slug": school_slug,
                        "team_slug": team.get("name", ""),
                        "caselist_slug": caselist_slug,
                    })
                progress.advance(task)

        INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(INDEX_PATH, "w") as f:
            json.dump(index, f, indent=2)

        console.print(
            f"[green]✓ Indexed {len(index['teams'])} teams → {INDEX_PATH}[/green]"
        )
        return index

    def load_team_index(self) -> dict:
        """Load the team index from disk, or return empty dict if not built."""
        if INDEX_PATH.exists():
            with open(INDEX_PATH) as f:
                return json.load(f)
        return {}

    def search_debater(
        self,
        name: str,
        school: str = "",
        caselist_slug: str = "hsld25",
        top_n: int = 5,
    ) -> list[dict]:
        """
        Fuzzy-search the local index for a debater by name (+ optional school).
        Returns a ranked list of matching team records from the index.

        Requires build_team_index() to have been run first.
        """
        import difflib

        index = self.load_team_index()
        if not index:
            console.print(
                "[yellow]Team index not found. Run 'build index' first for "
                "fast opponent search.[/yellow]"
            )
            return []

        if index.get("caselist") != caselist_slug:
            console.print(
                f"[yellow]Index is for '{index.get('caselist')}', "
                f"not '{caselist_slug}'. Rebuild index.[/yellow]"
            )
            return []

        name_lower = name.lower().strip()
        name_tokens = name_lower.split()
        school_lower = school.lower().strip()

        scored = []
        for team in index["teams"]:
            debater = team["debater"].lower()
            debater_tokens = debater.split()
            school_val = team["school"].lower()

            # Score: best match across all token pairs + full-name match
            token_scores = [
                difflib.SequenceMatcher(None, nt, dt).ratio()
                for nt in name_tokens
                for dt in debater_tokens
            ]
            name_score = max(token_scores) if token_scores else 0.0
            name_score = max(
                name_score,
                difflib.SequenceMatcher(None, name_lower, debater).ratio(),
            )

            if name_score < 0.5:
                continue

            if school_lower:
                school_score = difflib.SequenceMatcher(
                    None, school_lower, school_val
                ).ratio()
                combined = name_score * 0.7 + school_score * 0.3
            else:
                combined = name_score

            scored.append((combined, team))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [t for _, t in scored[:top_n]]

    def save_results(self, records: list[TeamRecord], output_path: Path | None = None):
        """Save scraped records to JSON."""
        output = output_path or DATA_DIR / "opencaselist" / "all_teams.json"
        output.parent.mkdir(parents=True, exist_ok=True)

        data = [r.model_dump(mode="json") for r in records]
        with open(output, "w") as f:
            json.dump(data, f, indent=2, default=str)

        console.print(f"[green]✓ Saved {len(records)} team records to {output}[/green]")

    def print_stats(self):
        """Print scraping statistics."""
        console.print("\n[bold cyan]═══ Scrape Statistics ═══[/bold cyan]")
        for key, val in self.stats.items():
            emoji = "📊" if val > 0 else "  "
            console.print(f"  {emoji} {key}: [bold]{val}[/bold]")


# ─── CLI Entry Point ──────────────────────────────────────────────────────────

def main():
    """Run the OpenCaselist scraper."""
    console.print("\n[bold magenta]═══ LD Debate AI — OpenCaselist Scraper ═══[/bold magenta]\n")

    scraper = OpenCaselistScraper()

    records = scraper.scrape_all(caselist_filter="hsld25")

    scraper.save_results(records)
    scraper.print_stats()

    console.print(
        f"\n[green]Done! Scraped {len(records)} teams with disclosure data.[/green]"
    )


if __name__ == "__main__":
    main()
