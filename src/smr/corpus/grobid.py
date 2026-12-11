"""Cliente mínimo do serviço GROBID (https://grobid.readthedocs.io)."""

import json
from pathlib import Path

import requests


class GrobidError(RuntimeError):
    pass


class GrobidClient:
    @classmethod
    def from_config(cls, grobid_config, session=None) -> "GrobidClient":
        return cls(grobid_config.url, timeout_s=grobid_config.timeout_s, session=session)

    def __init__(self, url: str, timeout_s: int = 300, session=None):
        self.url = url.rstrip("/")
        self.timeout_s = timeout_s
        self.session = session or requests.Session()
        # Sem consolidação: o GROBID não consulta serviços externos, o que mantém
        # a extração determinística e offline. O título vem da Crossref (crossref.py).
        self.params = {
            "consolidateHeader": "0",
            "consolidateCitations": "0",
            "consolidateFunders": "0",
            "segmentSentences": "0",
        }

    def check_alive(self) -> None:
        try:
            response = self.session.get(f"{self.url}/api/isalive", timeout=10)
        except requests.RequestException as exc:
            raise GrobidError(
                f"GROBID não está acessível em {self.url}. Suba o serviço com `make grobid-up`."
            ) from exc
        if response.status_code != 200 or response.text.strip().lower() != "true":
            raise GrobidError(f"GROBID respondeu, mas não está pronto: {response.text!r}")

    def version(self) -> str:
        """Versão do GROBID, por exemplo "0.9.0"."""
        response = self.session.get(f"{self.url}/api/version", timeout=10)
        response.raise_for_status()
        text = response.text.strip()
        # Versões recentes respondem em JSON ({"version": ..., "revision": ...}).
        try:
            return str(json.loads(text)["version"])
        except (ValueError, KeyError, TypeError):
            return text

    def process_fulltext(self, pdf_path: Path) -> str:
        with pdf_path.open("rb") as fh:
            response = self.session.post(
                f"{self.url}/api/processFulltextDocument",
                files={"input": (pdf_path.name, fh, "application/pdf")},
                data=self.params,
                timeout=self.timeout_s,
            )
        if response.status_code != 200:
            raise GrobidError(
                f"GROBID falhou em {pdf_path.name}: "
                f"HTTP {response.status_code} {response.text[:200]}"
            )
        return response.text
