"""Smoke: the CLI entry point builds and parses without touching a model."""

from __future__ import annotations

import main


def test_parser_defaults() -> None:
    args = main.build_parser().parse_args(["do something"])
    assert args.task == "do something"
    assert args.mode == "code"
    assert args.provider is None


def test_parser_accepts_repeatable_flags() -> None:
    args = main.build_parser().parse_args(
        ["--allow-path", "a", "--allow-path", "b", "--doc", "x.md", "task"]
    )
    assert args.allow_paths == ["a", "b"]
    assert args.docs == ["x.md"]
