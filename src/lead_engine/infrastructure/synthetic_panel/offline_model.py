"""Free, deterministic stand-in model for dry runs and tests. Not a prediction."""

from decimal import Decimal

from lead_engine.application.synthetic_panel import ReactionResult
from lead_engine.domain.synthetic_panel import (
    MessageVariant,
    ModelPricing,
    PersonaReaction,
    SyntheticPersona,
)

OFFLINE_PRICING = ModelPricing(
    model="offline-heuristic",
    input_usd_per_mtok=Decimal("0.000001"),
    output_usd_per_mtok=Decimal("0.000001"),
)


class OfflineHeuristicModel:
    """Scores copy with simple rules so the pipeline can be exercised without an API key."""

    @property
    def pricing(self) -> ModelPricing:
        return OFFLINE_PRICING

    def react(self, persona: SyntheticPersona, variant: MessageVariant) -> ReactionResult:
        text = variant.text.lower()
        interest = 3
        objection = "No queda claro qué gano yo."
        if len(variant.text) > 400:
            interest -= 1
            objection = "Mensaje demasiado largo para leerlo en el celular."
        if "gratis" in text or "s/0" in text:
            interest += 1
        if "http" in text and "desconf" in persona.attitude.lower():
            interest -= 1
            objection = "No abro enlaces de desconocidos."
        interest = max(1, min(5, interest))
        reaction = PersonaReaction(
            persona_id=persona.persona_id,
            variant_id=variant.variant_id,
            would_reply=interest >= 4,
            interest=interest,
            main_objection=objection,
            what_works="Simulación offline: sin análisis real.",
            reply_in_own_words="(modo offline, sin respuesta generada)",
        )
        return ReactionResult(reaction=reaction, input_tokens=0, output_tokens=0)
