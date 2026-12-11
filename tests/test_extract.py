import json
from pathlib import Path

from smr.corpus.extract import run_extraction

TEI = (Path(__file__).parent / "fixtures" / "sample.tei.xml").read_text(encoding="utf-8")


class FakeGrobid:
    def __init__(self, version="0.9.0", consolidate="0"):
        self._version = version
        self.calls = 0
        self.params = {"consolidateHeader": consolidate}

    def check_alive(self):
        pass

    def version(self):
        return self._version

    def process_fulltext(self, pdf_path):
        self.calls += 1
        return TEI


def setup_dirs(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "Paper One.pdf").write_bytes(b"pdf-1")
    return raw, tmp_path / "interim", tmp_path / "processed"


def test_extraction_writes_tei_article_and_index(tmp_path):
    raw, interim, processed = setup_dirs(tmp_path)
    index = run_extraction(raw, interim, processed, FakeGrobid())

    assert (interim / "paper-one.tei.xml").is_file()
    article = json.loads((processed / "articles" / "paper-one.json").read_text())
    assert article["title"] == "A synthetic study of gap reconstruction"
    assert article["grobid"]["version"] == "0.9.0"
    assert index[0]["paragraphs"] == 4 and index[0]["est_tokens"] > 0
    assert (processed / "articles" / "index.json").is_file()


def test_cache_is_reused_only_for_same_pdf_and_version(tmp_path):
    raw, interim, processed = setup_dirs(tmp_path)
    client = FakeGrobid()
    run_extraction(raw, interim, processed, client)
    run_extraction(raw, interim, processed, client)
    assert client.calls == 1

    new_params = FakeGrobid(consolidate="1")
    run_extraction(raw, interim, processed, new_params)
    assert new_params.calls == 1

    run_extraction(raw, interim, processed, FakeGrobid(version="0.9.1"))
    (raw / "Paper One.pdf").write_bytes(b"pdf-1-alterado")
    other = FakeGrobid(version="0.9.1")
    run_extraction(raw, interim, processed, other)
    assert other.calls == 1


class FakeCrossref:
    def __init__(self, record):
        self.record = record
        self.calls = 0

    def lookup(self, doi):
        self.calls += 1
        return self.record


def test_title_comes_from_crossref_and_is_cached(tmp_path):
    raw, interim, processed = setup_dirs(tmp_path)
    crossref = FakeCrossref({"title": "Título real", "container_title": "Journal of Tests"})
    index = run_extraction(raw, interim, processed, FakeGrobid(), crossref)
    run_extraction(raw, interim, processed, FakeGrobid(), crossref)

    article = json.loads((processed / "articles" / "paper-one.json").read_text())
    assert article["title"] == "Título real"
    assert index[0]["title_source"] == "crossref"
    assert crossref.calls == 1


def test_journal_name_from_grobid_is_discarded_when_crossref_has_no_title(tmp_path):
    raw, interim, processed = setup_dirs(tmp_path)
    tei = TEI.replace("A synthetic study of gap reconstruction", "Some Journal")

    class Grobid(FakeGrobid):
        def process_fulltext(self, pdf_path):
            return tei

    crossref = FakeCrossref({"title": "", "container_title": "Some Journal"})
    index = run_extraction(raw, interim, processed, Grobid(), crossref)
    assert index[0]["title_source"] is None


def test_crossref_failure_is_reported_and_extraction_continues(tmp_path, capsys):
    from smr.corpus.crossref import CrossrefError

    class Failing:
        def lookup(self, doi):
            raise CrossrefError("ConnectionError: sem rede")

    raw, interim, processed = setup_dirs(tmp_path)
    index = run_extraction(raw, interim, processed, FakeGrobid(), Failing())
    assert index[0]["title_source"] == "grobid"
    assert "Crossref falhou" in capsys.readouterr().out


def test_interim_has_only_tei_and_meta_per_article(tmp_path):
    raw, interim, processed = setup_dirs(tmp_path)
    crossref = FakeCrossref({"title": "Título real", "container_title": "Journal of Tests"})
    run_extraction(raw, interim, processed, FakeGrobid(), crossref)

    assert sorted(p.name for p in interim.iterdir()) == ["paper-one.meta.json", "paper-one.tei.xml"]
    meta = json.loads((interim / "paper-one.meta.json").read_text())
    assert meta["grobid"]["version"] == "0.9.0"
    assert meta["crossref"]["title"] == "Título real"
    assert meta["crossref"]["doi"] == "10.1234/test.2025.1"


def test_crossref_is_kept_when_only_grobid_changes(tmp_path):
    raw, interim, processed = setup_dirs(tmp_path)
    crossref = FakeCrossref({"title": "Título real", "container_title": "Journal of Tests"})
    run_extraction(raw, interim, processed, FakeGrobid(), crossref)
    run_extraction(raw, interim, processed, FakeGrobid(version="0.9.1"), crossref)
    assert crossref.calls == 1
