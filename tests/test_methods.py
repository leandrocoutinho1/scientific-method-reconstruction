import pytest

from smr.cases.methods import auto_methods_sections, methods_sections


def sec(number, title):
    level = len(number.strip(".").split(".")) if number else None
    return {"number": number, "level": level, "title": title, "blocks": []}


def titles(sections, indexes):
    return [sections[i]["title"] for i in indexes]


def test_methods_between_background_and_results():
    s = [
        sec("1.", "Introduction"),
        sec("2.", "Related work"),
        sec("3.", "Materials and methods"),
        sec("3.1.", "Data"),
        sec(None, "Unnumbered heading."),
        sec("4.", "Results and discussion"),
        sec("5.", "Conclusion"),
    ]
    assert titles(s, auto_methods_sections(s)) == [
        "Materials and methods",
        "Data",
        "Unnumbered heading.",
    ]


@pytest.mark.parametrize(
    "stop",
    ["Experiments and results", "Experimental study", "Deployment", "Evaluation"],
)
def test_methods_stop_at_experiments_or_deployment(stop):
    s = [sec("1.", "Introduction"), sec("2.", "Proposed method"), sec("3.", stop)]
    assert titles(s, auto_methods_sections(s)) == ["Proposed method"]


@pytest.mark.parametrize(
    "keep", ["Experimental procedure", "Experimental design", "Experimental setup"]
)
def test_experimental_procedure_design_setup_stay_in_methods(keep):
    s = [
        sec("1.", "Introduction"),
        sec("2.", "Proposed method"),
        sec("3.", keep),
        sec("4.", "Results"),
    ]
    assert titles(s, auto_methods_sections(s)) == ["Proposed method", keep]


def test_no_methods_when_first_section_after_background_is_results():
    s = [sec("1.", "Introduction"), sec("2.", "Results")]
    assert auto_methods_sections(s) == []


def test_methods_sections_uses_article_sections():
    article = {"article_id": "x", "sections": [sec("1.", "Introduction"), sec("2.", "Method")]}
    assert methods_sections(article) == [1]
