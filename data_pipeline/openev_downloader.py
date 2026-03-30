"""
Open Evidence File Downloader — Downloads camp-produced evidence files.

Usage:
    python -m data_pipeline.openev_downloader

Pulls files from the OpenCaselist Open Evidence API endpoint,
filtering for LD-relevant content from NSD, SNFI, Harvard, VBI, etc.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table

from data_pipeline.schema import OpenEvFile, CampSource

load_dotenv()
console = Console()

# ─── Configuration ────────────────────────────────────────────────────────────

API_BASE = "https://api.opencaselist.com/v1"
DATA_DIR = Path(os.getenv("RAW_DATA_DIR", "./data/raw"))
REQUEST_DELAY = 0.5

# Keywords that indicate LD-relevant files
LD_KEYWORDS = [
    # LD-specific
    "ld", "lincoln", "douglas", "value", "criterion",
    # Philosophy
    "framework", "phil", "kant", "util", "deont", "hegel", "rawls",
    "nozick", "singer", "contractual", "virtue", "ethics", "moral",
    "justice", "morality", "autonomy", "rights", "obligation",
    "social contract", "foucault", "deleuze", "nietzsche",
    # K files (used heavily in LD)
    "kritik", "capitalism", "settler", "colonialism", "afropessimism",
    "disability", "queerness", "security", "anthro", "humanism",
    # Theory / strategy files
    "theory", "topicality", "counterplan", "disadvantage",
]

# Camp name mappings for identification
CAMP_IDENTIFIERS = {
    "nsd": CampSource.NSD,
    "national symposium": CampSource.NSD,
    "snfi": CampSource.SNFI,
    "stanford": CampSource.SNFI,
    "harvard": CampSource.HARVARD,
    "hdc": CampSource.HARVARD,
    "utd": CampSource.UTD,
    "mean green": CampSource.UTD,
    "vbi": CampSource.VBI,
    "victory briefs": CampSource.VBI,
    "isd": CampSource.ISD,
    # Actual camps present in the API
    "cndi": CampSource.OTHER,   # Chicago NDI
    "gds": CampSource.OTHER,    # Georgetown Debate Seminar
    "endi": CampSource.OTHER,   # Emory NDI
    "um7": CampSource.OTHER,    # UMich 7-week
    "umich": CampSource.OTHER,
    "michigan": CampSource.OTHER,
    "emory": CampSource.OTHER,
    "chicago": CampSource.OTHER,
    "georgetown": CampSource.OTHER,
}


class OpenEvDownloader:
    """Downloads and catalogs Open Evidence files for LD debate."""

    def __init__(self, username: str | None = None, password: str | None = None):
        self.session = requests.Session()
        self.username = username or os.getenv("TABROOM_USERNAME", "")
        self.password = password or os.getenv("TABROOM_PASSWORD", "")
        self.authenticated = False
        self.stats = {
            "total_files_found": 0,
            "ld_relevant_files": 0,
            "files_downloaded": 0,
            "errors": 0,
        }

    def login(self) -> bool:
        """Authenticate with Tabroom credentials."""
        if not self.username or not self.password:
            console.print(
                "[red]Missing credentials![/red] "
                "Set TABROOM_USERNAME and TABROOM_PASSWORD in .env"
            )
            return False

        try:
            time.sleep(REQUEST_DELAY)
            resp = self.session.post(
                f"{API_BASE}/login",
                json={
                    "username": self.username,
                    "password": self.password,
                },
            )
            if resp.status_code in (200, 201):
                self.authenticated = True
                console.print("[green]✓ Authenticated[/green]")
                return True
        except Exception as e:
            console.print(f"[red]Login error: {e}[/red]")

        return False

    def get_files(self, year: int | None = None) -> list[dict]:
        """Fetch the Open Evidence file index for a given year."""
        params = {}
        if year:
            params["year"] = year

        try:
            time.sleep(REQUEST_DELAY)
            resp = self.session.get(f"{API_BASE}/openev", params=params)
            if resp.status_code == 200:
                files = resp.json()
                self.stats["total_files_found"] += len(files)
                return files
        except Exception as e:
            console.print(f"[red]Error fetching files: {e}[/red]")
            self.stats["errors"] += 1

        return []

    def is_ld_relevant(self, file_data: dict) -> bool:
        """Check if a file is relevant to Lincoln-Douglas debate."""
        searchable = " ".join([
            file_data.get("title", ""),
            file_data.get("camp", ""),
            file_data.get("lab", ""),
            file_data.get("filename", ""),
            json.dumps(file_data.get("tags", {})),
        ]).lower()

        return any(kw in searchable for kw in LD_KEYWORDS)

    def identify_camp(self, camp_name: str) -> CampSource:
        """Identify which camp produced a file."""
        lower = camp_name.lower().strip()
        # Exact match first
        if lower in CAMP_IDENTIFIERS:
            return CAMP_IDENTIFIERS[lower]
        # Substring match fallback
        for identifier, source in CAMP_IDENTIFIERS.items():
            if identifier in lower:
                return source
        return CampSource.OTHER

    def download_file(self, file_path: str, output_dir: Path) -> Optional[Path]:
        """Download a single Open Evidence file."""
        try:
            time.sleep(REQUEST_DELAY)
            resp = self.session.get(
                f"{API_BASE}/download",
                params={"path": file_path},
                stream=True,
            )
            if resp.status_code != 200:
                return None

            filename = Path(file_path).name
            output_path = output_dir / filename
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)

            self.stats["files_downloaded"] += 1
            return output_path

        except Exception as e:
            console.print(f"[red]Download error: {e}[/red]")
            self.stats["errors"] += 1
            return None

    def download_all(
        self,
        years: list[int] | None = None,
        ld_only: bool = True,
        max_files: int | None = None,
    ) -> list[OpenEvFile]:
        """
        Download all Open Evidence files.

        Args:
            years: Specific years to download. None = all available.
            ld_only: If True, only download LD-relevant files.
            max_files: Limit total downloads (for testing).
        """
        if not self.authenticated:
            if not self.login():
                return []

        # Default to recent years
        if years is None:
            years = list(range(2020, 2027))

        all_files: list[OpenEvFile] = []
        download_count = 0

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            console=console,
        ) as progress:
            year_task = progress.add_task(
                "Processing years", total=len(years)
            )

            for year in years:
                progress.update(
                    year_task, description=f"Open Evidence {year}"
                )

                raw_files = self.get_files(year)
                if not raw_files:
                    progress.advance(year_task)
                    continue

                # Filter to LD-relevant if requested
                if ld_only:
                    relevant = [f for f in raw_files if self.is_ld_relevant(f)]
                    self.stats["ld_relevant_files"] += len(relevant)
                else:
                    relevant = raw_files
                    self.stats["ld_relevant_files"] += len(relevant)

                console.print(
                    f"  [cyan]{year}:[/cyan] {len(relevant)} LD files "
                    f"(of {len(raw_files)} total)"
                )

                file_task = progress.add_task(
                    f"  Downloading {year}", total=len(relevant)
                )

                for f in relevant:
                    if max_files and download_count >= max_files:
                        break

                    camp = self.identify_camp(f.get("camp", ""))
                    output_dir = (
                        DATA_DIR / "openev" / str(year) / camp.value
                    )

                    file_path = f.get("path", "")
                    if file_path:
                        downloaded = self.download_file(file_path, output_dir)

                        raw_tags = f.get("tags", {})
                        if isinstance(raw_tags, str):
                            try:
                                raw_tags = json.loads(raw_tags)
                            except Exception:
                                raw_tags = {}
                        ev_file = OpenEvFile(
                            openev_id=f.get("openev_id"),
                            title=f.get("title", ""),
                            path=file_path,
                            year=year,
                            camp=camp.value,
                            lab=f.get("lab"),
                            tags=raw_tags,
                            filename=f.get("filename", ""),
                        )
                        all_files.append(ev_file)
                        download_count += 1

                    progress.advance(file_task)

                progress.advance(year_task)

        return all_files

    def save_catalog(
        self, files: list[OpenEvFile], output_path: Path | None = None
    ):
        """Save the file catalog as JSON."""
        output = output_path or DATA_DIR / "openev" / "catalog.json"
        output.parent.mkdir(parents=True, exist_ok=True)

        data = [f.model_dump(mode="json") for f in files]
        with open(output, "w") as f:
            json.dump(data, f, indent=2, default=str)

        console.print(f"[green]✓ Saved catalog of {len(files)} files to {output}[/green]")

    def print_summary(self, files: list[OpenEvFile]):
        """Print a summary table of downloaded files by camp."""
        table = Table(title="Open Evidence Summary")
        table.add_column("Camp", style="cyan")
        table.add_column("Files", justify="right", style="green")
        table.add_column("Years", style="yellow")

        # Group by camp
        from collections import defaultdict
        camp_data: dict[str, dict] = defaultdict(
            lambda: {"count": 0, "years": set()}
        )
        for f in files:
            camp_data[f.camp]["count"] += 1
            camp_data[f.camp]["years"].add(f.year)

        for camp, data in sorted(camp_data.items()):
            years_str = ", ".join(str(y) for y in sorted(data["years"]))
            table.add_row(camp, str(data["count"]), years_str)

        console.print(table)

        console.print(f"\n[bold cyan]═══ Download Stats ═══[/bold cyan]")
        for key, val in self.stats.items():
            console.print(f"  {key}: [bold]{val}[/bold]")


# ─── CLI Entry Point ──────────────────────────────────────────────────────────

def main():
    console.print(
        "\n[bold magenta]═══ LD Debate AI — Open Evidence Downloader ═══[/bold magenta]\n"
    )

    downloader = OpenEvDownloader()

    files = downloader.download_all(
        years=list(range(2022, 2027)),
        ld_only=True,
    )

    downloader.save_catalog(files)
    downloader.print_summary(files)

    console.print(f"\n[green]Done! Downloaded {len(files)} Open Evidence files.[/green]")


if __name__ == "__main__":
    main()
