"""Synthetic message panel: LLM personas react to outreach copy before real outreach.

Results are a *synthetic signal* for comparing message variants. They are never evidence
of demand and must not be stored as lead evidence.
"""

from collections.abc import Iterable, Sequence
from decimal import ROUND_HALF_UP, Decimal
from statistics import fmean

from pydantic import BaseModel, ConfigDict, Field, field_validator

from lead_engine.domain.sectors import get_sector

SYNTHETIC_SIGNAL_NOTICE = (
    "SEÑAL SINTÉTICA: opiniones generadas por un modelo de lenguaje que imita a dueños de "
    "MYPE. Sirven para comparar versiones de un mensaje, no prueban que exista demanda."
)

PANEL_SECTOR_IDS: tuple[str, ...] = (
    "construction-real-estate",
    "health",
    "logistics-transport",
    "commerce-distribution",
)

_USD_QUANTUM = Decimal("0.000001")


def _nonblank(value: str) -> str:
    if not value.strip():
        raise ValueError("text must not be blank")
    return value.strip()


class SyntheticPersona(BaseModel):
    """A fictional Peruvian MYPE decision maker used only inside the synthetic panel."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    persona_id: str
    sector_id: str
    subsector_id: str | None = None
    business: str
    role: str
    context: str
    attitude: str

    @field_validator("persona_id")
    @classmethod
    def valid_id(cls, value: str) -> str:
        if not value or value != value.strip() or value.lower() != value:
            raise ValueError("persona_id must be a non-empty lowercase identifier")
        return value

    @field_validator("sector_id")
    @classmethod
    def known_sector(cls, value: str) -> str:
        try:
            get_sector(value)
        except LookupError as exc:
            raise ValueError(str(exc)) from exc
        return value

    @field_validator("business", "role", "context", "attitude")
    @classmethod
    def nonblank_text(cls, value: str) -> str:
        return _nonblank(value)


class MessageVariant(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    variant_id: str
    text: str = Field(max_length=2000)

    @field_validator("variant_id", "text")
    @classmethod
    def nonblank_text(cls, value: str) -> str:
        return _nonblank(value)


class PersonaReaction(BaseModel):
    """One persona's structured reaction to one message variant."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    persona_id: str
    variant_id: str
    would_reply: bool
    interest: int = Field(ge=1, le=5)
    main_objection: str
    what_works: str
    reply_in_own_words: str


class ModelPricing(BaseModel):
    """USD price per million tokens."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    model: str
    input_usd_per_mtok: Decimal = Field(gt=0)
    output_usd_per_mtok: Decimal = Field(gt=0)

    def cost(self, input_tokens: int, output_tokens: int) -> Decimal:
        if input_tokens < 0 or output_tokens < 0:
            raise ValueError("token counts must not be negative")
        raw = (
            Decimal(input_tokens) * self.input_usd_per_mtok
            + Decimal(output_tokens) * self.output_usd_per_mtok
        ) / Decimal(1_000_000)
        return raw.quantize(_USD_QUANTUM, rounding=ROUND_HALF_UP)


# Claude Haiku 5.5 list price for prompts up to 100K tokens (panel prompts are far smaller).
HAIKU_5_5_PRICING = ModelPricing(
    model="claude-haiku-5-5",
    input_usd_per_mtok=Decimal("0.10"),
    output_usd_per_mtok=Decimal("0.50"),
)


class SpendPolicy(BaseModel):
    """Hard monthly cap for the panel, checked against a worst-case estimate before any call."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    monthly_cap_usd: Decimal = Field(gt=0)
    max_input_tokens_per_call: int = Field(gt=0)
    max_output_tokens_per_call: int = Field(gt=0)

    def worst_case_cost(self, pricing: ModelPricing, calls: int) -> Decimal:
        per_call = pricing.cost(self.max_input_tokens_per_call, self.max_output_tokens_per_call)
        return per_call * calls

    def ensure_within_cap(self, spent_this_month: Decimal, planned_worst_case: Decimal) -> None:
        if spent_this_month + planned_worst_case > self.monthly_cap_usd:
            raise PanelBudgetExceeded(
                f"El panel costaría hasta USD {planned_worst_case:.4f} y este mes ya van "
                f"USD {spent_this_month:.4f} de un tope de USD {self.monthly_cap_usd:.2f}. "
                "Reduce versiones o rubros, o espera al próximo mes."
            )


DEFAULT_SPEND_POLICY = SpendPolicy(
    monthly_cap_usd=Decimal("0.50"),
    max_input_tokens_per_call=2500,
    max_output_tokens_per_call=1024,
)


class PanelBudgetExceeded(ValueError):
    """Raised before any model call when a run could pass the monthly cap."""


class VariantSummary(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    variant_id: str
    responses: int
    reply_rate: float
    mean_interest: float
    reply_rate_by_sector: dict[str, float]
    objections: tuple[str, ...]


class PanelReport(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    notice: str = SYNTHETIC_SIGNAL_NOTICE
    model: str
    variants: tuple[MessageVariant, ...]
    summaries: tuple[VariantSummary, ...]
    reactions: tuple[PersonaReaction, ...]
    calls: int
    input_tokens: int
    output_tokens: int
    cost_usd: Decimal


def summarize_variants(
    variants: Sequence[MessageVariant],
    personas: Iterable[SyntheticPersona],
    reactions: Sequence[PersonaReaction],
) -> tuple[VariantSummary, ...]:
    sector_of = {persona.persona_id: persona.sector_id for persona in personas}
    summaries: list[VariantSummary] = []
    for variant in variants:
        own = [r for r in reactions if r.variant_id == variant.variant_id]
        if not own:
            summaries.append(
                VariantSummary(
                    variant_id=variant.variant_id,
                    responses=0,
                    reply_rate=0.0,
                    mean_interest=0.0,
                    reply_rate_by_sector={},
                    objections=(),
                )
            )
            continue
        by_sector: dict[str, list[bool]] = {}
        for reaction in own:
            by_sector.setdefault(sector_of[reaction.persona_id], []).append(reaction.would_reply)
        summaries.append(
            VariantSummary(
                variant_id=variant.variant_id,
                responses=len(own),
                reply_rate=round(sum(r.would_reply for r in own) / len(own), 3),
                mean_interest=round(fmean(r.interest for r in own), 2),
                reply_rate_by_sector={
                    sector: round(sum(values) / len(values), 3)
                    for sector, values in sorted(by_sector.items())
                },
                objections=tuple(r.main_objection for r in own if r.main_objection.strip()),
            )
        )
    return tuple(summaries)
