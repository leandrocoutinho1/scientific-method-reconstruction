from smr.config import GrobidConfig, load_config
from smr.corpus.grobid import GrobidClient


def test_grobid_never_consults_external_services():
    client = GrobidClient.from_config(GrobidConfig("http://x", 10))
    assert client.params["consolidateHeader"] == "0"
    assert client.params["consolidateCitations"] == "0"
    assert client.params["consolidateFunders"] == "0"


def test_repository_config_enables_crossref():
    assert load_config().crossref.enabled


class FakeResponse:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        pass


class FakeSession:
    def __init__(self, text):
        self.text = text

    def get(self, url, timeout=None):
        return FakeResponse(self.text)


def test_version_parses_json_response():
    session = FakeSession('{"version":"0.9.0","revision":"0.9.0"}')
    assert GrobidClient("http://x", session=session).version() == "0.9.0"


def test_version_accepts_plain_text_response():
    assert GrobidClient("http://x", session=FakeSession("0.8.1\n")).version() == "0.8.1"
