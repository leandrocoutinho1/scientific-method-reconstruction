import pytest

from smr.secrets import get_secret, read_dotenv


def test_read_dotenv_ignores_comments_and_quotes(tmp_path):
    env = tmp_path / ".env"
    env.write_text('# comentário\nA=1\nB="dois"\n\nINVALIDA\n')
    assert read_dotenv(env) == {"A": "1", "B": "dois"}


def test_environment_wins_over_dotenv(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("KEY=do-arquivo\n")
    monkeypatch.setenv("KEY", "do-ambiente")
    assert get_secret("KEY", env) == "do-ambiente"


def test_missing_secret_explains_what_to_do(tmp_path, monkeypatch):
    monkeypatch.delenv("NADA", raising=False)
    with pytest.raises(ValueError, match=".env"):
        get_secret("NADA", tmp_path / ".env")
