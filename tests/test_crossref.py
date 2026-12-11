import pytest
import requests

from smr.corpus.crossref import CrossrefClient, CrossrefError


class FakeResponse:
    def __init__(self, status, payload):
        self.status_code = status
        self._payload = payload

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, response):
        self.response = response
        self.urls = []

    def get(self, url, headers=None, timeout=None):
        self.urls.append(url)
        return self.response


def test_lookup_returns_title_and_journal():
    payload = {"message": {"title": ["Real title "], "container-title": ["Some Journal"]}}
    session = FakeSession(FakeResponse(200, payload))
    record = CrossrefClient(session=session).lookup("10.1016/j.x.2020.1")
    assert record == {"title": "Real title", "container_title": "Some Journal"}
    assert session.urls == ["https://api.crossref.org/works/10.1016/j.x.2020.1"]


def test_lookup_returns_none_when_not_found():
    assert CrossrefClient(session=FakeSession(FakeResponse(404, {}))).lookup("10.1/x") is None


def test_server_error_raises():
    with pytest.raises(CrossrefError, match="HTTP 503"):
        CrossrefClient(session=FakeSession(FakeResponse(503, {}))).lookup("10.1/x")


def test_network_error_raises_with_reason():
    class Broken:
        def get(self, *args, **kwargs):
            raise requests.ConnectionError("sem rede")

    with pytest.raises(CrossrefError, match="ConnectionError"):
        CrossrefClient(session=Broken()).lookup("10.1/x")
