"""Cliente mínimo da API do Ollama (https://github.com/ollama/ollama/blob/main/docs/api.md)."""

import json

import requests


def with_tag(model: str) -> str:
    """O Ollama usa a etiqueta "latest" quando o nome do modelo não tem etiqueta."""
    return model if ":" in model else f"{model}:latest"


class OllamaError(RuntimeError):
    """Erro de chamada. `transient` indica se vale tentar de novo (timeout, conexão, 5xx)."""

    def __init__(self, message: str, transient: bool):
        super().__init__(message)
        self.transient = transient


class OllamaClient:
    def __init__(self, url: str, timeout_s: int = 900, session=None):
        self.url = url.rstrip("/")
        self.timeout_s = timeout_s
        self.session = session or requests.Session()

    def _get(self, path: str) -> dict:
        try:
            response = self.session.get(f"{self.url}{path}", timeout=15)
        except requests.RequestException as exc:
            raise OllamaError(
                f"Ollama não está acessível em {self.url}. Abra o aplicativo do Ollama "
                f"ou rode `ollama serve`. ({type(exc).__name__})",
                transient=False,
            ) from exc
        response.raise_for_status()
        return response.json()

    def version(self) -> str:
        return self._get("/api/version").get("version", "")

    def model_digest(self, model: str) -> str:
        wanted = with_tag(model)
        for entry in self._get("/api/tags").get("models", []):
            if wanted in (with_tag(entry.get("name", "")), with_tag(entry.get("model", ""))):
                return entry.get("digest", "")
        raise OllamaError(
            f"Modelo {model} não está instalado. Rode `ollama pull {model}`.", transient=False
        )

    def chat(self, model: str, system: str, user: str, options: dict, schema: dict) -> dict:
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "format": schema,
            "think": False,
            "stream": False,
            "options": options,
        }
        try:
            response = self.session.post(
                f"{self.url}/api/chat", data=json.dumps(payload), timeout=self.timeout_s
            )
        except requests.Timeout as exc:
            raise OllamaError(f"timeout após {self.timeout_s}s", transient=True) from exc
        except requests.RequestException as exc:
            raise OllamaError(f"{type(exc).__name__}: {exc}", transient=True) from exc
        if response.status_code >= 500:
            raise OllamaError(f"HTTP {response.status_code}: {response.text[:200]}", True)
        if response.status_code != 200:
            raise OllamaError(f"HTTP {response.status_code}: {response.text[:200]}", False)
        return response.json()
