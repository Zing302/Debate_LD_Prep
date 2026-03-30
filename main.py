"""
LD Debate AI — Main entry point.

Usage:
    python main.py                    # Interactive chat mode
    python main.py --model gpt-4o    # Use specific model
    python main.py --provider anthropic --model claude-3-5-sonnet-20241022
"""

import argparse

from rich.console import Console
from rich.panel import Panel

from agents.orchestrator import Orchestrator

console = Console()


def main():
    parser = argparse.ArgumentParser(description="LD Debate AI Prep System")
    parser.add_argument(
        "--model", default="claude-sonnet-4-20250514",
        help="LLM model to use (default: gpt-4o)",
    )
    parser.add_argument(
        "--provider", default="anthropic",
        choices=["openai", "anthropic"],
        help="LLM provider (default: openai)",
    )
    parser.add_argument(
        "--index", action="store_true",
        help="Build the team + evidence index from OpenCaselist before starting",
    )
    args = parser.parse_args()

    if args.index:
        console.print(Panel(
            "[cyan]Building OpenCaselist indexes...[/cyan]\n"
            "This downloads the full team list and evidence from hsld26.",
            title="Index Builder",
            border_style="cyan",
        ))
        from data_pipeline.opencaselist_scraper import OpenCaselistScraper
        from data_pipeline.evidence_retriever import build_cites_index, build_openev_index
        scraper = OpenCaselistScraper()
        scraper.build_team_index()
        n_cites = build_cites_index()
        n_openev = build_openev_index()
        console.print(
            f"[green]✓ Indexes ready: {n_cites} cites + {n_openev} openev cards. "
            "Starting chat...[/green]\n"
        )

    console.print(Panel(
        "[bold magenta]🏆 LD Debate AI — Tournament Prep System[/bold magenta]\n\n"
        "[cyan]Your personal AI debate coach trained on real national circuit data.[/cyan]\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "[bold]What I can do:[/bold]\n"
        "  📋 [green]set topic[/green]    → Set the resolution you're prepping\n"
        "  🔍 [green]analyze topic[/green] → Deep topic analysis with Aff/Neg strategies\n"
        "  📝 [green]build case[/green]   → Generate a complete Aff or Neg case\n"
        "  🕵️ [green]scout[/green]        → Research an opponent's disclosure\n"
        "  ⚖️ [green]judge[/green]        → Analyze a judge's paradigm and adapt\n"
        "  🥊 [green]practice CX[/green]  → Cross-examination drill\n"
        "  🎤 [green]rebuttal drill[/green] → Practice rebuttals\n"
        "  🧭 [green]strategy[/green]     → Get strategic advice for your round\n\n"
        "[dim]Type 'quit' to exit • Using {model} via {provider}[/dim]".format(
            model=args.model, provider=args.provider
        ),
        title="🏆 LD Debate AI",
        subtitle="Powered by real national circuit data",
        border_style="magenta",
    ))

    orchestrator = Orchestrator(model=args.model, provider=args.provider)

    while True:
        try:
            console.print()
            user_input = console.input("[bold cyan]You:[/bold cyan] ")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Good luck at your next tournament! 🎯[/dim]")
            break

        if user_input.lower() in ("quit", "exit", "q"):
            console.print("[dim]Good luck at your next tournament! 🎯[/dim]")
            break

        if not user_input.strip():
            continue

        console.print("[dim]⏳ Thinking...[/dim]")

        try:
            from rich.markdown import Markdown
            response = orchestrator.process(user_input)
            console.print()
            console.print(Panel(
                Markdown(response),
                title=f"[bold green]Coach[/bold green]",
                border_style="green",
            ))
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")
            console.print("[dim]Make sure your API keys are set in .env[/dim]")


if __name__ == "__main__":
    main()
