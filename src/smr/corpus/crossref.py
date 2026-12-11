"""Consulta de metadados na Crossref (https://api.crossref.org) pelo DOI."""

from urllib.parse import quote

import requests

API_URL = "https://api.crossref.org/works/"
USER_AGENT = "smr/0.1 (https://github.com/leandrocoutinho1/scientific-method-reconstruction)"


class CrossrefError(RuntimeError):
    pass


class CrossrefClient:
    def __init__(self, timeout_s: int = 30, session=None):
        self.timeout_s = timeout_s
        self.session = session or requests.Session()

    def lookup(self, doi: str) -> dict | None:
        """Devolve {"title", "container_title"}, ou None se o DOI não existir na Crossref.

        Falhas de rede ou respostas inesperadas levantam CrossrefError.
        """
        try:
            response = self.session.get(
                API_URL + quote(doi, safe="/"),
                headers={"User-Agent": USER_AGENT},
                timeout=self.timeout_s,
            )
        except requests.RequestException as exc:
            raise CrossrefError(f"{type(exc).__name__}: {exc}") from exc
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise CrossrefError(f"HTTP {response.status_code}")
        message = response.json().get("message", {})
        titles = message.get("title") or []
        containers = message.get("container-title") or []
        if not titles:
            return None
        return {"title": titles[0].strip(), "container_title": (containers or [None])[0]}
