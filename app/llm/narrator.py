"""Narração personalizada da partida (formal, humorística ou técnica)."""

from app.llm import client
from app.llm.context import build_match_context, context_as_text
from app.llm.prompts import NARRATION_STYLES, NARRATION_SYSTEM, NARRATION_USER

# O estilo humorístico ganha mais "criatividade"; os outros ficam mais contidos.
TEMPERATURES = {"formal": 0.3, "humoristico": 0.9, "tecnico": 0.4}


def narrate_match(match_data: dict, style: str = "formal") -> str:
    if style not in NARRATION_STYLES:
        raise ValueError(f"Estilo inválido: {style}. Use um de: {', '.join(NARRATION_STYLES)}")

    context = build_match_context(match_data)
    return client.chat(
        system=NARRATION_SYSTEM.format(style=NARRATION_STYLES[style]),
        user=NARRATION_USER.format(context=context_as_text(context)),
        temperature=TEMPERATURES[style],
        max_tokens=3000,
    )
