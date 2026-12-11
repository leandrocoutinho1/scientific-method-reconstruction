"""Montagem do texto de um artigo normalizado, opcionalmente com a lacuna marcada."""

MARKER = "[MISSING_TEXT]"
CHARS_PER_TOKEN = 4  # estimativa grosseira; a contagem real vem do Ollama na reconstrução


def estimate_tokens(text: str) -> int:
    return len(text) // CHARS_PER_TOKEN


def section_heading(section: dict) -> str:
    return " ".join(p for p in (section["number"], section["title"]) if p)


def render_article(
    article: dict,
    section_indexes: list[int] | None = None,
    gap: tuple[int, int] | None = None,
    front_matter: bool = True,
) -> str:
    """Texto do artigo.

    - section_indexes: seções a incluir (todas, se None);
    - gap: (índice da seção, índice do bloco) substituído por MARKER;
    - front_matter: inclui título, resumo e legendas (forma "artigo completo").
    """
    parts = []
    if front_matter:
        if article["title"]:
            parts.append(article["title"])
        if article["abstract"]:
            parts.append("Abstract\n" + "\n\n".join(article["abstract"]))

    indexes = range(len(article["sections"])) if section_indexes is None else section_indexes
    for si in indexes:
        section = article["sections"][si]
        blocks = [
            MARKER if gap == (si, bi) else block["text"]
            for bi, block in enumerate(section["blocks"])
        ]
        heading = section_heading(section)
        body = "\n\n".join(blocks)
        parts.append("\n".join(p for p in (heading, body) if p))

    if front_matter and article["captions"]:
        parts.append("\n".join(c["text"] for c in article["captions"]))
    return "\n\n".join(p for p in parts if p)
