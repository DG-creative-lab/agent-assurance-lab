from typing import Protocol

from assurance_lab.contracts import Project

from .domain import Document, Hit


class SearchIndex(Protocol):
    def search(
        self, project: Project, documents: list[Document], terms: tuple[str, ...]
    ) -> list[Hit]: ...


class Model(Protocol):
    name: str

    def complete(self, system: str, data: dict, schema: dict, tokens: int) -> dict: ...
