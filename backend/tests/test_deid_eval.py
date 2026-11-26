from __future__ import annotations

from pathlib import Path

import pytest

from app.services import deidentify
from app.services.deid_eval import evaluate_examples, load_examples

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_phi_examples.jsonl"


def test_regex_fallback_on_synthetic_examples(monkeypatch: pytest.MonkeyPatch) -> None:
    # Without this, Presidio would try to download a spaCy model during the test.
    monkeypatch.setattr(deidentify, "_get_analyzer", lambda: None)

    metrics = evaluate_examples(load_examples(FIXTURE))

    assert metrics.examples == 3
    # The regex fallback has no pattern for names, so the third example is missed.
    assert metrics.missed_phi_count == 1
    assert metrics.phi_recall == 0.8333
