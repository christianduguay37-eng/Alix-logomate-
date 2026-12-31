#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aides communes des solveurs QCM V3 : match unique, abstention si ambigu."""
from __future__ import annotations

import re
from typing import Callable, Optional, Sequence

_NEG_RE = re.compile(
    r"\b(?:except|not\s+true|is\s+not|are\s+not|incorrect|false|least\s+likely)\b",
    re.IGNORECASE,
)


def qlow(text: str) -> str:
    return (text or "").lower()


def is_except_question(question: str) -> bool:
    return bool(_NEG_RE.search(question or ""))


def unique_choice(choices: Sequence[str], pred: Callable[[str], bool]) -> Optional[int]:
    hits = [i for i, ch in enumerate(choices) if pred(qlow(ch))]
    return hits[0] if len(hits) == 1 else None


def unique_choice_all(choices: Sequence[str], needles: Sequence[str]) -> Optional[int]:
    def _pred(cl: str) -> bool:
        return all(n in cl for n in needles)

    return unique_choice(choices, _pred)


def unique_choice_any(choices: Sequence[str], needles: Sequence[str]) -> Optional[int]:
    def _pred(cl: str) -> bool:
        return any(n in cl for n in needles)

    return unique_choice(choices, _pred)
