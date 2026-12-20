"""Synthetic message panel commands. Paid model calls happen only with explicit confirmation."""

import string
from pathlib import Path
from typing import Annotated

import typer

from lead_engine.application.synthetic_panel import (
    PersonaReactionModel,
    ReactionFailed,
    SyntheticPanelService,
    current_month,
    render_markdown,
)
from lead_engine.domain.synthetic_panel import (
    DEFAULT_SPEND_POLICY,
    PANEL_SECTOR_IDS,
    MessageVariant,
    PanelBudgetExceeded,
)
from lead_engine.domain.synthetic_personas import personas_for_sectors
from lead_engine.infrastructure.synthetic_panel.ledger import DEFAULT_LEDGER_PATH, JsonSpendLedger
from lead_engine.infrastructure.synthetic_panel.offline_model import OfflineHeuristicModel

panel_app = typer.Typer(
    help="Synthetic panel: compare outreach message variants with fictional MYPE personas.",
    no_args_is_help=True,
)

SectorOption = Annotated[
    list[str] | None,
    typer.Option("--sector", help="Sector ID; repeat to combine. Default: the 4 launch sectors."),
]
LedgerOption = Annotated[
    Path, typer.Option("--ledger", envvar="LEAD_ENGINE_PANEL_LEDGER", help="Spend ledger file.")
]


def _sectors(sector: list[str] | None) -> tuple[str, ...]:
    chosen = tuple(sector) if sector else PANEL_SECTOR_IDS
    unknown = sorted(set(chosen) - set(PANEL_SECTOR_IDS))
    if unknown:
        raise typer.BadParameter(f"No personas for: {', '.join(unknown)}")
    return chosen


def _variants(messages: list[str], files: list[Path]) -> tuple[MessageVariant, ...]:
    texts = list(messages) + [path.read_text(encoding="utf-8") for path in files]
    if not texts:
        raise typer.BadParameter("Provide --message or --message-file at least once")
    if len(texts) > len(string.ascii_uppercase):
        raise typer.BadParameter("Too many variants")
    return tuple(
        MessageVariant(variant_id=string.ascii_uppercase[i], text=text)
        for i, text in enumerate(texts)
    )


@panel_app.command("personas")
def list_personas(sector: SectorOption = None) -> None:
    for persona in personas_for_sectors(_sectors(sector)):
        typer.echo(f"{persona.persona_id}\t{persona.sector_id}\t{persona.business}")


@panel_app.command("spend")
def spend(ledger: LedgerOption = DEFAULT_LEDGER_PATH) -> None:
    spent = JsonSpendLedger(ledger).spent(current_month())
    cap = DEFAULT_SPEND_POLICY.monthly_cap_usd
    typer.echo(f"{current_month()}: USD {spent:.4f} de USD {cap:.2f}")


@panel_app.command("run")
def run(
    message: Annotated[list[str] | None, typer.Option("--message")] = None,
    message_file: Annotated[list[Path] | None, typer.Option("--message-file")] = None,
    sector: SectorOption = None,
    out: Annotated[
        Path | None, typer.Option("--out", help="Write the Markdown report here.")
    ] = None,
    offline: Annotated[
        bool, typer.Option("--offline", help="Free rule-based dry run, no API call.")
    ] = False,
    yes: Annotated[bool, typer.Option("--yes", help="Skip the cost confirmation.")] = False,
    ledger: LedgerOption = DEFAULT_LEDGER_PATH,
) -> None:
    variants = _variants(message or [], message_file or [])
    personas = personas_for_sectors(_sectors(sector))
    model: PersonaReactionModel
    if offline:
        model = OfflineHeuristicModel()
    else:
        from lead_engine.infrastructure.synthetic_panel.claude_model import ClaudePersonaModel

        model = ClaudePersonaModel()
    service = SyntheticPanelService(model, JsonSpendLedger(ledger))
    calls = len(personas) * len(variants)
    if not offline:
        estimate = service.estimate(personas, len(variants))
        typer.echo(f"{calls} llamadas a {model.pricing.model}; costo máximo USD {estimate:.4f}")
        if not yes and not typer.confirm("¿Continuar?"):
            raise typer.Exit(code=1)
    try:
        report = service.run(personas, variants)
    except (PanelBudgetExceeded, ReactionFailed, ValueError) as error:
        typer.echo(f"ERROR: {error}", err=True)
        raise typer.Exit(code=1) from error
    markdown = render_markdown(report, personas)
    if out:
        out.write_text(markdown, encoding="utf-8")
        typer.echo(f"Informe: {out}")
    else:
        typer.echo(markdown)
    for summary in report.summaries:
        typer.echo(
            f"{summary.variant_id}: responde {summary.reply_rate:.0%}, "
            f"interés {summary.mean_interest:.2f}",
            err=True,
        )
    typer.echo(f"Costo real: USD {report.cost_usd:.4f}", err=True)
