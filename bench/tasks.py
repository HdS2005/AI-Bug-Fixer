"""Load the benchmark tasks: small buggy Python programs, each with tests and a reference fix."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

TASKS_DIR = Path(__file__).parent / "tasks"


@dataclass(frozen=True)
class Task:
    id: str
    name: str
    category: str
    bug: str  # human description only; never shown to the model
    code: str  # buggy solution.py
    tests: str
    reference: str  # known-correct solution.py, used for sanity checks only


def load_tasks(root: Path = TASKS_DIR) -> list[Task]:
    tasks = []
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        tasks.append(Task(
            id=d.name,
            name=meta["name"],
            category=meta["category"],
            bug=meta["bug"],
            code=(d / "solution.py").read_text(encoding="utf-8"),
            tests=(d / "test_solution.py").read_text(encoding="utf-8"),
            reference=(d / "reference.py").read_text(encoding="utf-8"),
        ))
    return tasks
