import json

from smr.cases.build import (
    EligibilityRules,
    build_cases,
    eligible_paragraphs,
    longest_shared_run,
)
from smr.cases.run import run_cases
from smr.corpus.render import MARKER


def para(text):
    return {"type": "paragraph", "text": text}


def words(prefix, n):
    return " ".join(f"{prefix}{i}" for i in range(n))


def make_article(article_id="art"):
    return {
        "article_id": article_id,
        "pdf_sha256": "f" * 64,
        "title": "Title",
        "abstract": ["Short abstract."],
        "captions": [{"type": "figure", "text": "Fig. 1. Caption."}],
        "sections": [
            {"number": "1.", "level": 1, "title": "Introduction", "blocks": [para(words("i", 50))]},
            {
                "number": "2.",
                "level": 1,
                "title": "Methods",
                "blocks": [
                    para(words("a", 50)),
                    {"type": "formula", "text": "y = x"},
                    para(words("b", 50)),
                    para(words("c", 10)),
                ],
            },
            {"number": "3.", "level": 1, "title": "Results", "blocks": [para(words("r", 50))]},
        ],
    }


RULES = EligibilityRules(min_words=40, max_words=250, leakage_ngram=10)


def test_eligibility_respects_length_neighbors_and_methods():
    article = make_article()
    eligible = eligible_paragraphs(article, [1], RULES)
    # "a" e "b" têm 50 palavras e vizinhos; "c" é curto; intro e resultados não são metodologia
    assert [p.text.split()[0] for p, _ in eligible] == ["a0", "b0"]


def test_leakage_excludes_paragraph_repeated_elsewhere():
    article = make_article()
    article["abstract"] = [words("a", 12)]  # 12 palavras seguidas do parágrafo "a"
    eligible = eligible_paragraphs(article, [1], RULES)
    assert [p.text.split()[0] for p, _ in eligible] == ["b0"]


def test_longest_shared_run():
    assert longest_shared_run("x y z w", "a x y z b", 10) == 3
    assert longest_shared_run("x y", "a b", 10) == 0


def test_contexts_mark_the_gap_once_and_hide_the_removed_text():
    cases, _ = build_cases({"art": make_article()}, {"art": [1]}, 1, None, RULES)
    case = cases[0]
    for context in case["contexts"].values():
        assert context["text"].count(MARKER) == 1
        assert case["removed_text"] not in context["text"]
    assert "Title" in case["contexts"]["full"]["text"]
    assert "Title" not in case["contexts"]["methods"]["text"]
    assert "Introduction" not in case["contexts"]["methods"]["text"]
    assert len(case["contexts"]["neighbors"]["text"].split()) < 150


def test_sampling_is_reproducible_and_independent_of_other_articles():
    articles = {f"art{i}": make_article(f"art{i}") for i in range(5)}
    methods = {aid: [1] for aid in articles}
    first, _ = build_cases(articles, methods, 42, None, RULES)
    again, _ = build_cases(articles, methods, 42, None, RULES)
    assert [c["gap"] for c in first] == [c["gap"] for c in again]

    only_two = {aid: articles[aid] for aid in ("art1", "art3")}
    subset, _ = build_cases(only_two, methods, 42, None, RULES)
    by_id = {c["case_id"]: c["gap"] for c in first}
    assert all(by_id[c["case_id"]] == c["gap"] for c in subset)


def test_limit_and_discarded_articles():
    articles = {"ok1": make_article("ok1"), "ok2": make_article("ok2"), "bad": make_article("bad")}
    methods = {"ok1": [1], "ok2": [1], "bad": []}
    cases, discarded = build_cases(articles, methods, 7, None, RULES)
    assert sorted(c["case_id"] for c in cases) == ["ok1", "ok2"]
    assert discarded == [{"article_id": "bad", "reason": "metodologia não identificada"}]

    limited, _ = build_cases(articles, methods, 7, 1, RULES)
    assert len(limited) == 1


def test_run_cases_writes_case_files_and_summary(tmp_path):
    processed = tmp_path / "processed"
    (processed / "articles").mkdir(parents=True)
    (processed / "articles" / "art.json").write_text(json.dumps(make_article()))

    cases, _ = run_cases(processed, ["art"], 1, None, RULES)
    summary = json.loads((processed / "cases.json").read_text())
    assert summary["cases"][0]["case_id"] == "art"
    assert "removed_text" not in summary["cases"][0]
    assert (processed / "cases" / "art.json").is_file()
