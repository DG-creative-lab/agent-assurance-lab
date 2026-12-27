"""Import a sanitised recording or open an exact revision for review."""

from dataclasses import replace
from datetime import UTC, datetime

from assurance_lab.contracts import Project

from .domain import AnswerReview, Observation, RecordedAnswer, Reference, RevisionConflict
from .ports import OpenRecords, Records


class Evidence:
    def __init__(self, open_records: OpenRecords) -> None:
        self._open = open_records

    def import_answer(self, project: Project, plugin_id: str, source: RecordedAnswer) -> Reference:
        ref = Reference(project, plugin_id, source.source_id, source.revision)
        with self._open(project, import_plugin=plugin_id) as access:
            if access.method is None or access.method.plugin_id != plugin_id:
                raise PermissionError("Project unavailable")
            if ref.revision > 1:
                previous = replace(ref, revision=ref.revision - 1)
                if access.records.find(previous) is None:
                    raise RevisionConflict("Missing preceding source revision")
            observation = Observation(
                project,
                plugin_id,
                access.method.version,
                source,
                access.person_id,
                datetime.now(UTC),
            )
            saved = access.records.append(observation)
            if saved.reference != ref or saved.source != source:
                raise RevisionConflict("Source revision already exists with different content")
            return ref

    def review(self, project: Project, reference: Reference) -> AnswerReview:
        with self._open(project, import_plugin=None) as access:
            return read_record(access.records, project, reference)


def read_record(records: Records, project: Project, reference: Reference) -> AnswerReview:
    """Resolve a pinned observation inside an already authorised project transaction."""
    if reference.project != project:
        raise PermissionError("Evidence unavailable")
    saved = records.find(reference)
    if saved is None or saved.reference != reference:
        raise PermissionError("Evidence unavailable")
    return AnswerReview(saved)
