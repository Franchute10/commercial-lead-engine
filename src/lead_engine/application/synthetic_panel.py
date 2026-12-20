"""Run a synthetic panel of personas over message variants under a hard monthly spend cap."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Protocol

from lead_engine.domain.synthetic_panel import (
    DEFAULT_SPEND_POLICY,
    MessageVariant,
    ModelPricing,
    PanelReport,
    PersonaReaction,
    SpendPolicy,
    SyntheticPersona,
    summarize_variants,
)


@dataclass(frozen=True)
class ReactionResult:
    reaction: PersonaReaction
    input_tokens: int
    output_tokens: int


class ReactionFailed(RuntimeError):
    """A model call that was billed but gave no usable reaction."""

    def __init__(self, message: str, input_tokens: int = 0, output_tokens: int = 0) -> None:
        super().__init__(message)
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens


class PersonaReactionModel(Protocol):
    """Port: produce one persona's reaction to one message variant."""

    @property
    def pricing(self) -> ModelPricing: ...

    def react(self, persona: SyntheticPersona, variant: MessageVariant) -> ReactionResult: ...


class SpendLedger(Protocol):
    """Port: persistent month-to-date spend for the panel."""

    def spent(self, month: str) -> Decimal: ...

    def record(self, month: str, amount: Decimal) -> None: ...


def current_month(now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> str:
    return now().strftime("%Y-%m")


class SyntheticPanelService:
    def __init__(
        self,
        model: PersonaReactionModel,
        ledger: SpendLedger,
        policy: SpendPolicy = DEFAULT_SPEND_POLICY,
        month: Callable[[], str] = current_month,
    ) -> None:
        self._model = model
        self._ledger = ledger
        self._policy = policy
        self._month = month

    def estimate(self, personas: Sequence[SyntheticPersona], variants: int) -> Decimal:
        return self._policy.worst_case_cost(self._model.pricing, len(personas) * variants)

    def run(
        self,
        personas: Sequence[SyntheticPersona],
        variants: Sequence[MessageVariant],
    ) -> PanelReport:
        if not personas:
            raise ValueError("Choose at least one persona")
        if not variants:
            raise ValueError("Provide at least one message variant")
        if len({v.variant_id for v in variants}) != len(variants):
            raise ValueError("Variant IDs must be unique")
        month = self._month()
        self._policy.ensure_within_cap(
            self._ledger.spent(month), self.estimate(personas, len(variants))
        )
        pricing = self._model.pricing
        reactions: list[PersonaReaction] = []
        input_tokens = output_tokens = 0
        cost = Decimal(0)
        try:
            for variant in variants:
                for persona in personas:
                    try:
                        result = self._model.react(persona, variant)
                    except ReactionFailed as failed:
                        cost += pricing.cost(failed.input_tokens, failed.output_tokens)
                        raise
                    reactions.append(result.reaction)
                    input_tokens += result.input_tokens
                    output_tokens += result.output_tokens
                    cost += pricing.cost(result.input_tokens, result.output_tokens)
        finally:
            # Record whatever was really spent, even if a call failed half way.
            if cost:
                self._ledger.record(month, cost)
        return PanelReport(
            model=pricing.model,
            variants=tuple(variants),
            summaries=summarize_variants(variants, personas, reactions),
            reactions=tuple(reactions),
            calls=len(reactions),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost,
        )


def render_markdown(report: PanelReport, personas: Sequence[SyntheticPersona]) -> str:
    by_id = {p.persona_id: p for p in personas}
    lines = [
        "# Panel sintético de mensajes",
        "",
        f"> {report.notice}",
        "",
        f"Modelo: `{report.model}` · Llamadas: {report.calls} · "
        f"Tokens: {report.input_tokens} entrada / {report.output_tokens} salida · "
        f"Costo: USD {report.cost_usd:.4f}",
        "",
        "## Resumen por versión",
        "",
        "| Versión | Respondería | Interés medio (1-5) | Respuesta por rubro |",
        "|---|---|---|---|",
    ]
    for s in report.summaries:
        sectors = ", ".join(f"{k}: {v:.0%}" for k, v in s.reply_rate_by_sector.items())
        lines.append(f"| {s.variant_id} | {s.reply_rate:.0%} | {s.mean_interest:.2f} | {sectors} |")
    for variant in report.variants:
        lines += ["", f"## Versión {variant.variant_id}", "", "```", variant.text, "```", ""]
        for r in (x for x in report.reactions if x.variant_id == variant.variant_id):
            persona = by_id.get(r.persona_id)
            who = persona.business if persona else r.persona_id
            mark = "responde" if r.would_reply else "no responde"
            lines += [
                f"- **{who}** ({mark}, interés {r.interest}/5)",
                f"  - Objeción: {r.main_objection}",
                f"  - Lo que funciona: {r.what_works}",
                f"  - Diría: “{r.reply_in_own_words}”",
            ]
    return "\n".join(lines) + "\n"
