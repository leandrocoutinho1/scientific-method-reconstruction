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
    )
    with pytest.raises(ValueError):
        load_config(path)
