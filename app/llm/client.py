"""Cliente do LLM (Groq). A chave e o modelo vêm do arquivo .env."""

import os

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

DEFAULT_MODEL = "openai/gpt-oss-120b"


class LLMConfigError(RuntimeError):
    """A chave da Groq não foi configurada."""


def get_model() -> str:
    return os.getenv("GROQ_MODEL", DEFAULT_MODEL)


def chat(system: str, user: str, temperature: float = 0.5, max_tokens: int = 2048) -> str:
    """Envia uma conversa simples (instrução + mensagem) e devolve o texto da resposta."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "sua_chave_aqui":
        raise LLMConfigError("GROQ_API_KEY não configurada. Copie .env.example para .env e preencha a chave.")

    model = get_model()
    extra = {}
    if model.startswith("openai/gpt-oss"):
        # Os modelos gpt-oss "raciocinam" antes de responder, e esse raciocínio consome
        # tokens do limite. Para resumir e narrar, um raciocínio curto é suficiente.
        extra["reasoning_effort"] = "low"

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
        **extra,
    )
    return (response.choices[0].message.content or "").strip()
