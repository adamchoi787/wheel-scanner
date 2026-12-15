"""Rich terminal rendering for scan results."""
from rich import box
from rich.console import Console
from rich.text import Text
from rich.table import Table

from .models import ScanConfig, TradeCandidate

console = Console()


def render_results(candidates: list[TradeCandidate], config: ScanConfig) -> None:
    if not candidates:
        console.print(
            "\n[bold yellow]No candidates found.[/bold yellow] "
            "Try lowering min_annualized_yield or widening the delta range in config.yaml."
        )
        return

    console.print()
    console.rule("[bold green]Wheel Scanner — Cash-Secured Put Candidates[/bold green]")
    console.print()

    table = _build_table(candidates)
    console.print(table)
    console.print(
        f"\n[dim]{len(candidates)} candidate(s) found. "
        f"Sorted by: [bold]{config.sort_by}[/bold]. "
        f"IV Rank shows N/A until 30 days of data are cached.[/dim]"
    )

    if config.show_research_prompts:
        _render_prompts(candidates)


def _build_table(candidates: list[TradeCandidate]) -> Table:
    table = Table(
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
        padding=(0, 1),
    )

    # Column order: action-relevant metrics first, then analytics
    table.add_column("Ticker",   no_wrap=True,    min_width=6)
    table.add_column("Price",    justify="right", min_width=7,  no_wrap=True)
    table.add_column("Strike",   justify="right", min_width=7,  no_wrap=True)
    table.add_column("Expiry",   no_wrap=True,    min_width=10)
    table.add_column("DTE",      justify="right", min_width=3,  no_wrap=True)
    table.add_column("Yield%",   justify="right", min_width=6,  no_wrap=True, style="bold")
    table.add_column("Delta",    justify="right", min_width=6,  no_wrap=True)
    table.add_column("Theta/d",  justify="right", min_width=7,  no_wrap=True)
    table.add_column("IV%",      justify="right", min_width=5,  no_wrap=True)
    table.add_column("IV Rank",  justify="right", min_width=7,  no_wrap=True)
    table.add_column("Flags",    no_wrap=True,    min_width=5)

    for c in candidates:
        yield_style = "bold green" if c.annualized_yield >= 25 else "green" if c.annualized_yield >= 15 else "yellow"
        iv_rank_str = f"{c.iv_rank:.0f}" if c.iv_rank is not None else "[dim]N/A[/dim]"

        table.add_row(
            c.ticker,
            f"{c.price:.2f}",
            f"{c.strike:.2f}",
            c.expiry,
            str(c.dte),
            Text(f"{c.annualized_yield:.1f}", style=yield_style),
            f"{c.delta:.3f}",
            f"{c.theta_per_day:.3f}",
            f"{c.implied_vol:.1f}",
            iv_rank_str,
            _build_flags(c),
        )

    return table


def _build_flags(c: TradeCandidate) -> str:
    flags = []
    if c.is_red_day:
        flags.append("[red]▼RED[/red]")
    if c.earnings_warning:
        date_str = c.earnings_date.strftime("%b%d") if c.earnings_date else "?"
        flags.append(f"[yellow]⚠{date_str}[/yellow]")
    return " ".join(flags) if flags else "[dim]—[/dim]"


def _render_prompts(candidates: list[TradeCandidate]) -> None:
    console.print()
    console.rule("[bold]News-Check Questions[/bold]")
    console.print("[dim]Event risks the model cannot see; check them with any news or search tool.[/dim]\n")

    for c in candidates:
        prompt = (
            f"Search news for {c.ticker} from the last 7 days. "
            f"Is there an earnings date before {c.expiry}? "
            f"Any negative catalysts, lawsuits, or analyst downgrades? "
            f"What would these mean for a ${c.strike} put expiring {c.expiry}?"
        )
        console.print(f"[bold cyan]── {c.ticker} ──[/bold cyan]")
        console.print(f"[white]{prompt}[/white]\n")
