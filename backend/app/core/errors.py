"""Structured error types with user-facing diagnostics and recovery hints."""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel


class TeddyErrorDetail(BaseModel):
    code: str
    title: str
    explanation: str
    likely_cause: str
    suggested_fix: str
    retryable: bool = True
    raw_error: Optional[str] = None


class TeddyException(Exception):
    def __init__(self, detail: TeddyErrorDetail):
        self.detail = detail
        super().__init__(f"{detail.title}: {detail.explanation}")


def make_error(
    code: str,
    title: str,
    explanation: str,
    likely_cause: str,
    suggested_fix: str,
    retryable: bool = True,
    raw_error: Optional[str] = None,
) -> TeddyErrorDetail:
    return TeddyErrorDetail(
        code=code,
        title=title,
        explanation=explanation,
        likely_cause=likely_cause,
        suggested_fix=suggested_fix,
        retryable=retryable,
        raw_error=raw_error,
    )
