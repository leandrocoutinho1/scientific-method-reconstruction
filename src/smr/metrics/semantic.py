"""Similaridade semântica: cosseno entre embeddings gerados pelo Ollama local."""

import math

from smr.llm.ollama import OllamaClient, OllamaError


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


class OllamaEmbedder:
    def __init__(self, client: OllamaClient, model: str):
        self.client, self.model = client, model

    def info(self) -> dict:
        return {
            "model": self.model,
            "digest": self.client.model_digest(self.model),
            "ollama_version": self.client.version(),
        }

    def embed(self, texts: list[str]) -> list[list[float]]:
        import json

        import requests

        try:
            response = self.client.session.post(
                f"{self.client.url}/api/embed",
                data=json.dumps({"model": self.model, "input": texts}),
                timeout=self.client.timeout_s,
            )
        except requests.RequestException as exc:
            raise OllamaError(f"Falha ao gerar embeddings: {exc}", transient=True) from exc
        if response.status_code != 200:
            raise OllamaError(
                f"Embeddings: HTTP {response.status_code} {response.text[:200]}", transient=False
            )
        embeddings = response.json().get("embeddings", [])
        if len(embeddings) != len(texts):
            raise OllamaError("Número de embeddings diferente do número de textos", False)
        return embeddings
