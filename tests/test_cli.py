import pytest

from smr.cli import STEPS, build_parser, main


def test_all_steps_are_registered():
    parser = build_parser()
    extra = {
        "judge-discard": ["--run", "runs/x", "--reason", "motivo"],
        "metrics": ["--run", "runs/x"],
    }
    for step in STEPS:
        assert parser.parse_args([step, *extra.get(step, [])]).step == step


def test_unknown_step_fails():
    with pytest.raises(SystemExit):
        build_parser().parse_args(["inexistente"])


def test_unimplemented_step_returns_2():
    assert main(["analyze"]) == 2


def test_pilot_and_run_accept_resume():
    args = build_parser().parse_args(["pilot", "--resume", "runs/x_pilot"])
    assert args.resume == "runs/x_pilot"
    assert build_parser().parse_args(["run"]).resume is None


def test_judge_discard_requires_run_and_reason():
    args = build_parser().parse_args(["judge-discard", "--run", "runs/x", "--reason", "cota"])
    assert (args.run, args.reason) == ("runs/x", "cota")
    with pytest.raises(SystemExit):
        build_parser().parse_args(["judge-discard", "--run", "runs/x"])
