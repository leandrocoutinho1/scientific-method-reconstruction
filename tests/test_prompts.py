import pytest

from smr import paths
from smr.corpus.render import MARKER
from smr.reconstruction.prompts import (
    PromptTemplate,
    combinations,
    load_prompts,
    load_system_prompt,
)

FOLDER = paths.PROMPTS_DIR / "reconstruction"
CONTEXT = f"Paragraph before.\n\n{MARKER}\n\nParagraph after."


@pytest.fixture(scope="module")
def prompts():
    return load_prompts(FOLDER)


def test_three_prompts_with_only_the_context_field(prompts):
    assert list(prompts) == ["simple", "structured", "detailed"]


def test_rendered_prompt_contains_context_once(prompts):
    for prompt in prompts.values():
        rendered = prompt.render(CONTEXT)
        assert rendered.count("Paragraph before.") == 1
        assert "$context" not in rendered


@pytest.mark.parametrize("bad", ["no marker", f"{MARKER} and {MARKER}"])
def test_context_must_have_exactly_one_marker(prompts, bad):
    with pytest.raises(ValueError):
        prompts["simple"].render(bad)


def test_dollar_signs_in_context_are_kept(prompts):
    rendered = prompts["simple"].render(f"Cost is $5 and $x.\n{MARKER}")
    assert "Cost is $5 and $x." in rendered


def test_prompts_ask_for_one_paragraph_without_length_target(prompts):
    for prompt in prompts.values():
        assert "single paragraph" in prompt.text
        assert "words" not in prompt.text.lower()
        assert '"reconstruction"' in prompt.text


def test_prompts_do_not_send_metadata_outside_the_context(prompts):
    for prompt in prompts.values():
        assert "Title:" not in prompt.text and "Section:" not in prompt.text


def test_template_with_extra_field_is_rejected(tmp_path):
    for name in ("simple", "structured", "detailed"):
        (tmp_path / f"{name}.txt").write_text("$context")
    (tmp_path / "detailed.txt").write_text("$context $target")
    with pytest.raises(ValueError):
        load_prompts(tmp_path)


def test_hash_changes_with_text():
    assert PromptTemplate("a", "x $context").sha256 != PromptTemplate("a", "y $context").sha256


def test_system_prompt_and_combinations():
    assert '"reconstruction"' in load_system_prompt(FOLDER).text
    combos = combinations()
    assert len(combos) == 9 and len(set(combos)) == 9
