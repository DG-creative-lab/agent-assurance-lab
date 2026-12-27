"""Serialise local operations and discard partial changes on an exception."""

from contextlib import contextmanager
from dataclasses import replace
from threading import Lock

from ..domain import Attempt, Conflict, Finding, Plan, Study, StudyKey


class MemoryStudies:
    def __init__(self):
        self._rows: dict[StudyKey, Study] = {}
        self._lock = Lock()

    @contextmanager
    def transaction(self):
        with self._lock:
            staged = MemoryStudies()
            staged._rows = self._rows.copy()
            yield staged
            self._rows = staged._rows

    def create(self, plan: Plan) -> None:
        if plan.key in self._rows:
            raise Conflict("Study already exists")
        self._rows[plan.key] = Study(plan)

    def load(self, key: StudyKey) -> Study | None:
        return self._rows.get(key)

    def add_attempt(self, key: StudyKey, attempt: Attempt) -> None:
        study = self._rows[key]
        self._rows[key] = replace(study, attempts=(*study.attempts, attempt))

    def add_finding(self, key: StudyKey, finding: Finding) -> None:
        study = self._rows[key]
        self._rows[key] = replace(study, findings=(*study.findings, finding))
