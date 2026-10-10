import csv
from collections.abc import Iterator
from pathlib import Path


def read_events(path: str | Path) -> Iterator[dict[str, str]]:
    with Path(path).open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)
