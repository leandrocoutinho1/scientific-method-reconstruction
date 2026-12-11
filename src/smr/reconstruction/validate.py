"""Validação da resposta do modelo (seção 6.5 do protocolo)."""

import json

from smr.corpus.render import MARKER

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {"reconstruction": {"type": "string"}},
    "required": ["reconstruction"],
}


def validate_response(raw: dict, num_ctx: int, num_predict: int) -> tuple[str | None, str | None]:
    """Devolve (reconstrução, None) se válida, ou (None, motivo) se inválida."""
    prompt_tokens = raw.get("prompt_eval_count") or 0
    if prompt_tokens + num_predict > num_ctx:
        return None, f"entrada possivelmente cortada ({prompt_tokens} + {num_predict} > {num_ctx})"
    if raw.get("done_reason") == "length":
        return None, "resposta cortada pelo limite de tokens (num_predict)"

    content = (raw.get("message") or {}).get("content", "")
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return None, "JSON inválido"
    if not isinstance(data, dict) or set(data) != {"reconstruction"}:
        return None, "JSON fora do schema"
    text = data["reconstruction"]
    if not isinstance(text, str) or not text.strip():
        return None, "reconstrução vazia"
    if MARKER in text:
        return None, "reconstrução contém o marcador"
    return text.strip(), None
