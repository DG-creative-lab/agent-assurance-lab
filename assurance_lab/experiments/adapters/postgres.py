"""Append study facts on the caller's scoped PostgreSQL transaction."""

from psycopg import Connection

from assurance_lab.contracts import EvidenceReference

from ..domain import Attempt, Conflict, Finding, Outcome, Plan, Study, StudyKey, Trial, Verdict


def _scope(key: StudyKey) -> tuple[str, ...]:
    return key.project.tenant_id, key.project.project_id, key.plugin_id, key.study_id


class PostgresStudies:
    def __init__(self, conn: Connection):
        self._conn = conn

    def create(self, plan: Plan) -> None:
        scope = _scope(plan.key)
        cursor = self._conn.execute(
            """INSERT INTO experiments.studies
               (tenant_id,project_id,plugin_id,study_id,plugin_version,protocol,evaluator,actor,sample_size)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
            (
                *scope,
                plan.plugin_version,
                plan.protocol,
                plan.evaluator,
                plan.created_by,
                len(plan.trials),
            ),
        )
        if cursor.rowcount != 1:
            raise Conflict("Study already exists")
        with self._conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO experiments.trials
                   (tenant_id,project_id,plugin_id,study_id,trial_id,sample_size,position,source_id,revision,target,actor)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                [
                    (
                        *scope,
                        t.trial_id,
                        len(plan.trials),
                        i,
                        t.source.source_id,
                        t.source.revision,
                        t.target,
                        plan.created_by,
                    )
                    for i, t in enumerate(plan.trials, 1)
                ],
            )

    def load(self, key: StudyKey) -> Study | None:
        scope = _scope(key)
        row = self._conn.execute(
            """SELECT plugin_version,protocol,evaluator,actor,sample_size FROM experiments.studies
               WHERE (tenant_id,project_id,plugin_id,study_id) = (%s,%s,%s,%s)""",
            scope,
        ).fetchone()
        if row is None:
            return None
        version, protocol, evaluator, actor, size = row
        trials = tuple(
            Trial(trial, EvidenceReference(key.project, key.plugin_id, source, revision), target)
            for trial, source, revision, target in self._conn.execute(
                """SELECT trial_id, source_id, revision, target FROM experiments.trials
                   WHERE (tenant_id,project_id,plugin_id,study_id) = (%s,%s,%s,%s) ORDER BY position""",
                scope,
            )
        )
        if len(trials) != size:
            raise Conflict("Incomplete trial assignments")
        plan = Plan(key, version, protocol, evaluator, trials, actor)
        attempts = []
        findings = []
        rows = self._conn.execute(
            """SELECT a.trial_id, a.attempt_no, a.outcome, a.actor, a.recorded_at,
                      f.evaluator, f.verdict, f.actor, f.recorded_at
               FROM experiments.attempts a LEFT JOIN experiments.findings f
                    USING (tenant_id,project_id,plugin_id,study_id,trial_id,attempt_no)
               WHERE (a.tenant_id,a.project_id,a.plugin_id,a.study_id) = (%s,%s,%s,%s)
               ORDER BY a.recorded_at, a.trial_id, a.attempt_no, f.recorded_at, f.evaluator""",
            scope,
        )
        for trial, number, state, person, at, rule, score, scorer, scored_at in rows:
            attempt = Attempt(trial, number, Outcome(state), person, at)
            if not attempts or attempts[-1] != attempt:
                attempts.append(attempt)
            if rule is not None:
                findings.append(Finding(trial, number, rule, Verdict(score), scorer, scored_at))
        findings.sort(key=lambda f: f.at)
        return Study(plan, tuple(attempts), tuple(findings))

    def add_attempt(self, key: StudyKey, attempt: Attempt) -> None:
        cursor = self._conn.execute(
            """INSERT INTO experiments.attempts
               (tenant_id,project_id,plugin_id,study_id,trial_id,attempt_no,outcome,actor,recorded_at)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
            (
                *_scope(key),
                attempt.trial_id,
                attempt.number,
                attempt.outcome.value,
                attempt.actor,
                attempt.at,
            ),
        )
        if cursor.rowcount != 1:
            raise Conflict("Attempt already recorded")

    def add_finding(self, key: StudyKey, finding: Finding) -> None:
        cursor = self._conn.execute(
            """INSERT INTO experiments.findings
               (tenant_id,project_id,plugin_id,study_id,trial_id,attempt_no,evaluator,verdict,actor,recorded_at)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
            (
                *_scope(key),
                finding.trial_id,
                finding.number,
                finding.evaluator,
                finding.verdict.value,
                finding.actor,
                finding.at,
            ),
        )
        if cursor.rowcount != 1:
            raise Conflict("Assessment already recorded")
