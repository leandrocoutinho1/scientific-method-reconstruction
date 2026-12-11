import json

import pytest
import requests

from smr.llm.ollama import OllamaClient, OllamaError


class Response:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code = status
        self._payload = payload or {}
        self.text = text

    def json(self):
        return self._payload

    def raise_for_status(self):
        pass


class Session:
    def __init__(self, post=None, get=None):
        self._post, self._get = post, get
        self.sent = None

    def post(self, url, data=None, timeout=None):
        self.sent = json.loads(data)
        if isinstance(self._post, Exception):
            raise self._post
        return self._post

    def get(self, url, timeout=None):
        return self._get


def test_chat_sends_schema_options_and_disables_thinking():
    session = Session(post=Response(payload={"message": {"content": "{}"}}))
    OllamaClient("http://x", session=session).chat(
        "m", "sys", "user", {"temperature": 0, "seed": 42}, {"type": "object"}
    )
    sent = session.sent
    assert sent["think"] is False and sent["stream"] is False
    assert sent["format"] == {"type": "object"}
    assert sent["options"] == {"temperature": 0, "seed": 42}
    assert [m["role"] for m in sent["messages"]] == ["system", "user"]


@pytest.mark.parametrize(
    "post,transient",
    [
        (requests.Timeout(), True),
        (requests.ConnectionError(), True),
        (Response(status=500, text="boom"), True),
        (Response(status=404, text="model not found"), False),
    ],
)
def test_errors_are_classified(post, transient):
    with pytest.raises(OllamaError) as info:
        OllamaClient("http://x", session=Session(post=post)).chat("m", "s", "u", {}, {})
    assert info.value.transient is transient


def test_model_digest_and_missing_model():
    tags = Response(payload={"models": [{"name": "qwen3:14b", "digest": "abc"}]})
    client = OllamaClient("http://x", session=Session(get=tags))
    assert client.model_digest("qwen3:14b") == "abc"
    with pytest.raises(OllamaError):
        client.model_digest("outro:7b")


def test_model_without_tag_matches_latest():
    tags = Response(payload={"models": [{"name": "bge-m3:latest", "digest": "xyz"}]})
    client = OllamaClient("http://x", session=Session(get=tags))
    assert client.model_digest("bge-m3") == "xyz"
    assert client.model_digest("bge-m3:latest") == "xyz"
    with pytest.raises(OllamaError):
        client.model_digest("bge-m3:567m")
