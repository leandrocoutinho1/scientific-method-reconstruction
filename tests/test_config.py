import pytest

from smr.config import load_config


def test_repository_config_loads():
    config = load_config()
    assert config.corpus.limit is None
    assert config.grobid.url.startswith("http")
    assert len(config.sha256) == 64


@pytest.mark.parametrize("limit", ["0", "-3", "dez"])
def test_invalid_limit_is_rejected(tmp_path, limit):
    path = tmp_path / "experiment.yaml"
    path.write_text(
        f"seed: 1\ncorpus:\n  raw_dir: data/raw\n  limit: {limit}\n"
        "cases:\n  min_words: 40\n  max_words: 250\n  leakage_ngram: 10\n"
        "grobid:\n  url: http://localhost:8070\n  timeout_s: 10\n"
        "reconstruction:\n  ollama_url: http://x\n  model: m\n  temperature: 0\n"
        "  seed: 1\n  num_ctx: 10\n  num_predict: 5\n  timeout_s: 5\n  max_attempts: 1\n"
        "metrics:\n  embedding_model: e\n"
        "judge:\n  provider: gemini\n  model: g\n  temperature: 0\n  seed: 1\n"
        "  max_output_tokens: 10\n  timeout_s: 5\n  max_attempts: 1\n"
        "  rpm: 5\n  tpm: 100\n  rpd: 20\n"
    )
    with pytest.raises(ValueError):
        load_config(path)
