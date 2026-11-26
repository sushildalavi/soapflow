"""
Adapter for a synthetic SOAP examples file.

The file is not committed: place it at data/synthetic/synthetic_soap_examples.json.
"""
import json
from pathlib import Path
from typing import Iterator

from scribe_datasets.adapters.base import BaseDatasetAdapter, SOAPExample

DATA_PATH = Path(__file__).parent.parent.parent / "data" / "synthetic" / "synthetic_soap_examples.json"


class SyntheticAdapter(BaseDatasetAdapter):
    """Loads synthetic SOAP examples from data/synthetic/synthetic_soap_examples.json."""

    def __init__(self):
        self._examples: list[SOAPExample] = []

    @property
    def name(self) -> str:
        return "synthetic"

    def load(self) -> None:
        with open(DATA_PATH, "r") as f:
            raw = json.load(f)
        self._examples = [
            SOAPExample(
                id=item["id"],
                transcript=item["transcript"],
                soap_note=item.get("reference_soap"),
                source="synthetic",
                metadata={"chief_complaint": item.get("chief_complaint")},
            )
            for item in raw
        ]

    def __iter__(self) -> Iterator[SOAPExample]:
        return iter(self._examples)

    def __len__(self) -> int:
        return len(self._examples)
