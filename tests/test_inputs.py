import pytest

from smr.corpus.inputs import article_id_from_name, list_pdfs


def test_article_id_is_slug_of_filename():
    assert article_id_from_name("A-Study_of (n,p) Reactions.pdf") == "a-study-of-n-p-reactions"


def test_article_id_is_truncated():
    assert len(article_id_from_name("x" * 200 + ".pdf")) == 60


def test_list_pdfs_sorted_and_ignores_other_files(tmp_path):
    (tmp_path / "b.pdf").write_bytes(b"b")
    (tmp_path / "a.PDF").write_bytes(b"a")
    (tmp_path / ".gitkeep").write_bytes(b"")
    (tmp_path / "notes.txt").write_bytes(b"x")
    pdfs = list_pdfs(tmp_path)
    assert [p.path.name for p in pdfs] == ["a.PDF", "b.pdf"]
    assert all(len(p.sha256) == 64 for p in pdfs)


def test_colliding_ids_are_rejected(tmp_path):
    (tmp_path / "My Paper.pdf").write_bytes(b"1")
    (tmp_path / "my-paper.pdf").write_bytes(b"2")
    with pytest.raises(ValueError):
        list_pdfs(tmp_path)


def test_missing_dir_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        list_pdfs(tmp_path / "nao-existe")
