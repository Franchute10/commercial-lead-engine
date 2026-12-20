import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from lead_engine.application.synthetic_panel import (
    ReactionFailed,
    ReactionResult,
    SyntheticPanelService,
    render_markdown,
)
from lead_engine.cli.main import app
from lead_engine.domain.synthetic_panel import (
    DEFAULT_SPEND_POLICY,
    HAIKU_5_5_PRICING,
    PANEL_SECTOR_IDS,
    SYNTHETIC_SIGNAL_NOTICE,
    MessageVariant,
    ModelPricing,
    PanelBudgetExceeded,
    PersonaReaction,
    SpendPolicy,
    SyntheticPersona,
)
from lead_engine.domain.synthetic_personas import DEFAULT_PANEL_PERSONAS, personas_for_sectors
from lead_engine.infrastructure.synthetic_panel.claude_model import ClaudePersonaModel
from lead_engine.infrastructure.synthetic_panel.ledger import JsonSpendLedger

VARIANTS = (
    MessageVariant(variant_id="A", text="Diagnóstico gratis de su ficha de Google."),
    MessageVariant(variant_id="B", text="Somos líderes en transformación digital."),
)


class MemoryLedger:
    def __init__(self, spent: Decimal = Decimal(0)) -> None:
        self.by_month: dict[str, Decimal] = {"2026-12": spent}

    def spent(self, month: str) -> Decimal:
        return self.by_month.get(month, Decimal(0))

    def record(self, month: str, amount: Decimal) -> None:
        self.by_month[month] = self.spent(month) + amount


class ScriptedModel:
    def __init__(self, fail_on: str | None = None) -> None:
        self.calls = 0
        self.fail_on = fail_on

    @property
    def pricing(self) -> ModelPricing:
        return HAIKU_5_5_PRICING

    def react(self, persona: SyntheticPersona, variant: MessageVariant) -> ReactionResult:
        self.calls += 1
        if persona.persona_id == self.fail_on:
            raise ReactionFailed("refused", input_tokens=500, output_tokens=100)
        likes = variant.variant_id == "A"
        return ReactionResult(
            reaction=PersonaReaction(
                persona_id=persona.persona_id,
                variant_id=variant.variant_id,
                would_reply=likes,
                interest=4 if likes else 2,
                main_objection="" if likes else "Suena a agencia",
                what_works="Gratis" if likes else "nada",
                reply_in_own_words="Ya, cuénteme" if likes else "(no responde)",
            ),
            input_tokens=1000,
            output_tokens=200,
        )


def service(model: ScriptedModel, ledger: MemoryLedger) -> SyntheticPanelService:
    return SyntheticPanelService(model, ledger, month=lambda: "2026-12")


def test_default_personas_cover_four_launch_sectors_evenly() -> None:
    for sector_id in PANEL_SECTOR_IDS:
        assert len(personas_for_sectors((sector_id,))) == 6
    assert len(DEFAULT_PANEL_PERSONAS) == 24


def test_pricing_matches_haiku_list_price() -> None:
    assert HAIKU_5_5_PRICING.cost(1_000_000, 0) == Decimal("0.10")
    assert HAIKU_5_5_PRICING.cost(0, 1_000_000) == Decimal("0.50")
    assert HAIKU_5_5_PRICING.cost(1000, 200) == Decimal("0.000200")


def test_full_launch_panel_with_three_variants_fits_default_cap() -> None:
    worst = DEFAULT_SPEND_POLICY.worst_case_cost(HAIKU_5_5_PRICING, 24 * 3)
    assert worst < DEFAULT_SPEND_POLICY.monthly_cap_usd / 5


def test_run_summarizes_variants_and_records_real_spend() -> None:
    ledger = MemoryLedger()
    personas = personas_for_sectors(("health", "logistics-transport"))
    report = service(ScriptedModel(), ledger).run(personas, VARIANTS)

    assert report.calls == 24
    assert report.notice == SYNTHETIC_SIGNAL_NOTICE
    a, b = report.summaries
    assert (a.reply_rate, a.mean_interest) == (1.0, 4.0)
    assert (b.reply_rate, b.mean_interest) == (0.0, 2.0)
    assert set(b.reply_rate_by_sector) == {"health", "logistics-transport"}
    assert report.cost_usd == Decimal("0.000200") * 24
    assert ledger.spent("2026-12") == report.cost_usd
    markdown = render_markdown(report, personas)
    assert "SEÑAL SINTÉTICA" in markdown and "Suena a agencia" in markdown


def test_budget_is_checked_before_any_call() -> None:
    model = ScriptedModel()
    ledger = MemoryLedger(spent=Decimal("0.4999"))
    with pytest.raises(PanelBudgetExceeded):
        service(model, ledger).run(personas_for_sectors(PANEL_SECTOR_IDS), VARIANTS)
    assert model.calls == 0
    assert ledger.spent("2026-12") == Decimal("0.4999")


def test_failed_call_still_records_spend() -> None:
    ledger = MemoryLedger()
    personas = personas_for_sectors(("health",))
    model = ScriptedModel(fail_on=personas[2].persona_id)
    with pytest.raises(ReactionFailed):
        service(model, ledger).run(personas, VARIANTS)
    expected = Decimal("0.000200") * 2 + HAIKU_5_5_PRICING.cost(500, 100)
    assert ledger.spent("2026-12") == expected


def test_rejects_duplicate_variants_and_empty_inputs() -> None:
    svc = service(ScriptedModel(), MemoryLedger())
    personas = personas_for_sectors(("health",))
    with pytest.raises(ValueError):
        svc.run(personas, (VARIANTS[0], VARIANTS[0]))
    with pytest.raises(ValueError):
        svc.run((), VARIANTS)
    with pytest.raises(ValueError):
        svc.run(personas, ())


def test_policy_rejects_overspend() -> None:
    policy = SpendPolicy(
        monthly_cap_usd=Decimal("0.01"), max_input_tokens_per_call=10, max_output_tokens_per_call=10
    )
    policy.ensure_within_cap(Decimal("0.005"), Decimal("0.005"))
    with pytest.raises(PanelBudgetExceeded):
        policy.ensure_within_cap(Decimal("0.006"), Decimal("0.005"))


def test_json_ledger_accumulates_per_month(tmp_path: Path) -> None:
    ledger = JsonSpendLedger(tmp_path / "nested" / "spend.json")
    assert ledger.spent("2026-12") == 0
    ledger.record("2026-12", Decimal("0.01"))
    ledger.record("2026-12", Decimal("0.02"))
    ledger.record("2027-01", Decimal("0.05"))
    assert ledger.spent("2026-12") == Decimal("0.03")
    assert JsonSpendLedger(tmp_path / "nested" / "spend.json").spent("2027-01") == Decimal("0.05")


@dataclass
class _Block:
    text: str
    type: str = "text"


@dataclass
class _Usage:
    input_tokens: int = 700
    output_tokens: int = 150


@dataclass
class _Response:
    content: list[_Block]
    stop_reason: str = "end_turn"
    usage: _Usage = field(default_factory=_Usage)


class _Messages:
    def __init__(self, response: _Response) -> None:
        self.response = response
        self.kwargs: dict[str, Any] = {}

    def create(self, **kwargs: Any) -> _Response:
        self.kwargs = kwargs
        return self.response


class _Client:
    def __init__(self, response: _Response) -> None:
        self.messages = _Messages(response)


def test_claude_adapter_requests_structured_low_effort_haiku() -> None:
    payload = {
        "would_reply": True,
        "interest": 4,
        "main_objection": "¿Cuánto cuesta después?",
        "what_works": "Es gratis",
        "reply_in_own_words": "Ya, mándeme el diagnóstico",
    }
    client = _Client(_Response(content=[_Block(json.dumps(payload))]))
    persona = personas_for_sectors(("health",))[0]
    result = ClaudePersonaModel(client=client).react(persona, VARIANTS[0])

    kwargs = client.messages.kwargs
    assert kwargs["model"] == "claude-haiku-5-5"
    assert kwargs["max_tokens"] == DEFAULT_SPEND_POLICY.max_output_tokens_per_call
    assert kwargs["output_config"]["effort"] == "low"
    assert kwargs["output_config"]["format"]["type"] == "json_schema"
    assert persona.business in kwargs["messages"][0]["content"]
    assert result.reaction.interest == 4
    assert (result.input_tokens, result.output_tokens) == (700, 150)


@pytest.mark.parametrize(
    "response",
    [
        _Response(content=[_Block("{}")], stop_reason="refusal"),
        _Response(content=[_Block("{}")], stop_reason="max_tokens"),
        _Response(content=[_Block("not json")]),
        _Response(content=[]),
    ],
)
def test_claude_adapter_reports_billed_failures(response: _Response) -> None:
    persona = personas_for_sectors(("health",))[0]
    with pytest.raises(ReactionFailed) as raised:
        ClaudePersonaModel(client=_Client(response)).react(persona, VARIANTS[0])
    assert (raised.value.input_tokens, raised.value.output_tokens) == (700, 150)


def test_cli_offline_run_writes_report_without_spend(tmp_path: Path) -> None:
    out = tmp_path / "panel.md"
    ledger = tmp_path / "spend.json"
    result = CliRunner().invoke(
        app,
        [
            "panel",
            "run",
            "--offline",
            "--sector",
            "health",
            "--message",
            "Diagnóstico gratis de su ficha de Google",
            "--out",
            str(out),
            "--ledger",
            str(ledger),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "SEÑAL SINTÉTICA" in out.read_text(encoding="utf-8")
    assert not ledger.exists()


def test_cli_rejects_sector_without_personas() -> None:
    result = CliRunner().invoke(
        app, ["panel", "run", "--offline", "--sector", "education", "--message", "Hola"]
    )
    assert result.exit_code != 0
