from pathlib import Path

import pytest

from smr.corpus.render import render_article
from smr.corpus.tei import parse_tei

FIXTURE = Path(__file__).parent / "fixtures" / "sample.tei.xml"


@pytest.fixture
def article():
    return parse_tei(FIXTURE.read_text(encoding="utf-8"))


def test_doi_is_extracted_lowercase(article):
    assert article["doi"] == "10.1234/test.2025.1"


def test_title_and_abstract(article):
    assert article["title"] == "A synthetic study of gap reconstruction"
    assert article["abstract"] == ["We study synthetic gaps.", "Second abstract paragraph."]


def test_sections_keep_order_numbers_and_levels(article):
    titles = [s["title"] for s in article["sections"]]
    assert titles == ["Introduction", "Data preparation", None]
    data = article["sections"][1]
    assert data["number"] == "3.2." and data["level"] == 2
    assert [b["type"] for b in data["blocks"]] == ["paragraph", "formula", "paragraph"]


def test_citation_text_is_kept_inline(article):
    assert article["sections"][0]["blocks"][0]["text"] == "Intro text with a citation [1]."


def test_captions_skip_footers_and_table_content(article):
    assert article["captions"] == [
        {"type": "figure", "text": "Fig. 1. Overview of the pipeline."},
        {"type": "table", "text": "Table 1 Dataset statistics."},
    ]


def test_long_captions_are_dropped_and_counted():
    long_desc = " ".join(["cell"] * 130)
    xml = FIXTURE.read_text(encoding="utf-8").replace(
        "<figDesc>Dataset statistics.</figDesc>", f"<figDesc>{long_desc}</figDesc>"
    )
    article = parse_tei(xml)
    assert [c["type"] for c in article["captions"]] == ["figure"]
    assert article["captions_dropped"] == 1


def test_caption_label_is_not_repeated():
    xml = FIXTURE.read_text(encoding="utf-8").replace(
        "<figDesc>Overview of the pipeline.</figDesc>",
        "<figDesc>Fig. 1. Overview of the pipeline.</figDesc>",
    )
    assert parse_tei(xml)["captions"][0]["text"] == "Fig. 1. Overview of the pipeline."


def test_back_matter_and_table_cells_are_excluded(article):
    text = render_article(article)
    assert "reviewers" not in text
    assert "Ref title" not in text
    assert "secret cell" not in text
    assert "We collected 100 samples." in text


def test_journal_name_as_title_is_treated_as_missing():
    xml = FIXTURE.read_text(encoding="utf-8").replace(
        "A synthetic study of gap reconstruction", "Journal of Tests"
    )
    assert parse_tei(xml)["title"] is None
