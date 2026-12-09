"""Sumarização da partida com LLM."""

from app.llm import client
from app.llm.context import build_match_context, context_as_text
from app.llm.prompts import SUMMARY_SYSTEM, SUMMARY_USER


def summarize_match(match_data: dict) -> str:
    """Transforma os eventos principais da partida em um resumo em texto."""
    context = build_match_context(match_data)
    return client.chat(
        system=SUMMARY_SYSTEM,
        user=SUMMARY_USER.format(context=context_as_text(context)),
        temperature=0.3,  # mais baixo = mais fiel aos fatos
    )
