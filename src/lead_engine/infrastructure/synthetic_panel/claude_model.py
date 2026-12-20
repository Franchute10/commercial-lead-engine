"""Claude Haiku 5.5 adapter for the synthetic panel. Requires the optional `panel` extra.

Credentials come from the environment (ANTHROPIC_API_KEY or an `ant auth login` profile).
"""

import json
from typing import Any

from lead_engine.application.synthetic_panel import ReactionFailed, ReactionResult
from lead_engine.domain.synthetic_panel import (
    DEFAULT_SPEND_POLICY,
    HAIKU_5_5_PRICING,
    MessageVariant,
    ModelPricing,
    PersonaReaction,
    SyntheticPersona,
)

SYSTEM_PROMPT = """\
Interpretas a una persona ficticia: dueña o encargada de una MYPE en el Perú. Te llega un \
mensaje comercial de alguien que no conoces (por WhatsApp o correo). Reacciona como reaccionaría \
esa persona en la vida real, con su actitud, su tiempo y su desconfianza, no como un asistente \
amable. Si el mensaje no te sirve o no lo entiendes, dilo. No inventes datos del negocio que no \
estén en la descripción. Responde en español peruano natural.

Campos:
- would_reply: true solo si de verdad contestarías el mensaje.
- interest: 1 (nada) a 5 (mucho).
- main_objection: la razón principal para no responder o dudar, en una frase.
- what_works: lo que sí te llamó la atención, en una frase (o "nada").
- reply_in_own_words: lo que escribirías de vuelta, o lo que pensarías si no respondes."""

REACTION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "would_reply": {"type": "boolean"},
        "interest": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
        "main_objection": {"type": "string"},
        "what_works": {"type": "string"},
        "reply_in_own_words": {"type": "string"},
    },
    "required": ["would_reply", "interest", "main_objection", "what_works", "reply_in_own_words"],
    "additionalProperties": False,
}


def persona_prompt(persona: SyntheticPersona, variant: MessageVariant) -> str:
    return (
        f"Tu negocio: {persona.business}\n"
        f"Quién eres: {persona.role}\n"
        f"Situación: {persona.context}\n"
        f"Actitud: {persona.attitude}\n\n"
        f"Mensaje recibido:\n<<<\n{variant.text}\n>>>"
    )


class PanelModelError(RuntimeError):
    """The panel model cannot be used (for example, the optional extra is missing)."""


def _default_client() -> Any:
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover - depends on installed extras
        raise PanelModelError(
            "Install the panel extra: pip install 'commercial-lead-engine[panel]'"
        ) from exc
    return anthropic.Anthropic()


class ClaudePersonaModel:
    def __init__(
        self,
        client: Any | None = None,
        pricing: ModelPricing = HAIKU_5_5_PRICING,
        max_tokens: int = DEFAULT_SPEND_POLICY.max_output_tokens_per_call,
    ) -> None:
        self._client: Any = client if client is not None else _default_client()
        self._pricing = pricing
        self._max_tokens = max_tokens

    @property
    def pricing(self) -> ModelPricing:
        return self._pricing

    def react(self, persona: SyntheticPersona, variant: MessageVariant) -> ReactionResult:
        response = self._client.messages.create(
            model=self._pricing.model,
            max_tokens=self._max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": persona_prompt(persona, variant)}],
            output_config={
                "effort": "low",
                "format": {"type": "json_schema", "schema": REACTION_SCHEMA},
            },
        )
        input_tokens = int(response.usage.input_tokens)
        output_tokens = int(response.usage.output_tokens)

        def failed(reason: str) -> ReactionFailed:
            return ReactionFailed(
                f"No usable reaction for {persona.persona_id}: {reason}",
                input_tokens,
                output_tokens,
            )

        if response.stop_reason != "end_turn":
            raise failed(f"stop_reason={response.stop_reason}")
        text = next((b.text for b in response.content if b.type == "text"), None)
        if text is None:
            raise failed("empty response")
        try:
            reaction = PersonaReaction(
                persona_id=persona.persona_id, variant_id=variant.variant_id, **json.loads(text)
            )
        except (ValueError, TypeError) as exc:
            raise failed("invalid JSON") from exc
        return ReactionResult(
            reaction=reaction, input_tokens=input_tokens, output_tokens=output_tokens
        )
