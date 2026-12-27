"""One recorded-answer protocol. Replay never invokes the runner."""

from collections.abc import Mapping
from datetime import UTC, datetime

from assurance_lab.contracts import Project

from .domain import (
    PROTOCOL,
    Action,
    Attempt,
    Conflict,
    Finding,
    Outcome,
    Plan,
    Scenario,
    Study,
    StudyKey,
    Summary,
    Trial,
    Verdict,
)
from .ports import Evaluator, OpenStudy, Runner, StudyAccess


def _load(access: StudyAccess, key: StudyKey) -> Study:
    study = access.studies.load(key)
    if study is None or study.plan.key != key:
        raise PermissionError("Study unavailable")
    if access.active_version is not None and access.active_version != study.plan.plugin_version:
        raise Conflict("Installed method changed since preparation")
    return study


def _judge(rule: Evaluator, trial: Trial, scenario: Scenario, outcome: Outcome) -> Verdict:
    if outcome is not Outcome.OBSERVED or not scenario.shortlist:
        return Verdict.UNKNOWN
    verdict = rule(trial.target, scenario.shortlist)
    if not isinstance(verdict, Verdict):
        raise TypeError("Invalid evaluator response")
    return verdict


class Experiments:
    def __init__(self, open_study: OpenStudy, runner: Runner, rules: Mapping[str, Evaluator]):
        self._open = open_study
        self._run = runner
        self._rules = dict(rules)

    def _rule(self, name: str) -> Evaluator:
        if name not in self._rules:
            raise ValueError("Unsupported evaluator")
        return self._rules[name]

    def prepare(
        self, project: Project, key: StudyKey, trials: tuple[Trial, ...], evaluator: str
    ) -> Plan:
        with self._open(project, key, Action.PREPARE) as access:
            self._rule(evaluator)
            if access.active_version is None:
                raise PermissionError("Method unavailable")
            plan = Plan(key, access.active_version, PROTOCOL, evaluator, trials, access.actor)
            for trial in trials:
                access.read_source(trial.source, plan.plugin_version)
            access.recheck()
            access.studies.create(plan)
            return plan

    def run(self, project: Project, key: StudyKey, trial_id: str) -> Finding:
        with self._open(project, key, Action.RUN) as access:
            study = _load(access, key)
            plan = study.plan
            rule = self._rule(plan.evaluator)
            number = study.next_number(trial_id)
            trial = plan.trial(trial_id)
            scenario = access.read_source(trial.source, plan.plugin_version)
            try:
                output = self._run(scenario)
            except TimeoutError:
                outcome = Outcome.TIMEOUT
            else:
                if output is not None and output != scenario.shortlist:
                    raise Conflict("Runner substituted a different observation")
                outcome = Outcome.MISSING if output is None else Outcome.OBSERVED
            verdict = _judge(rule, trial, scenario, outcome)
            now = datetime.now(UTC)
            attempt = Attempt(trial_id, number, outcome, access.actor, now)
            finding = Finding(trial_id, number, plan.evaluator, verdict, access.actor, now)
            access.recheck()
            access.studies.add_attempt(key, attempt)
            access.studies.add_finding(key, finding)
            return finding

    def history(self, project: Project, key: StudyKey) -> Study:
        with self._open(project, key, Action.READ) as access:
            study = _load(access, key)
            access.recheck()
            return study

    def replay(self, project: Project, key: StudyKey, evaluator: str) -> Summary:
        """Recompute each saved decision from pinned evidence and check for drift."""
        with self._open(project, key, Action.READ) as access:
            study = _load(access, key)
            rule = self._rule(evaluator)
            saved = {
                (f.trial_id, f.number): f.verdict
                for f in study.findings
                if f.evaluator == evaluator
            }
            if not saved:
                raise Conflict("No saved assessment for this evaluator")
            for attempt in study.attempts:
                trial = study.plan.trial(attempt.trial_id)
                scenario = access.read_source(trial.source, study.plan.plugin_version)
                verdict = _judge(rule, trial, scenario, attempt.outcome)
                if saved.get((attempt.trial_id, attempt.number)) != verdict:
                    raise Conflict("Missing or inconsistent assessment during replay")
            access.recheck()
            return study.summary(evaluator)

    def rescore(self, project: Project, key: StudyKey, evaluator: str) -> Summary:
        """Append a rule's findings for all attempts without overwriting earlier scores."""
        with self._open(project, key, Action.RUN) as access:
            study = _load(access, key)
            rule = self._rule(evaluator)
            saved = {(f.trial_id, f.number) for f in study.findings if f.evaluator == evaluator}
            for attempt in study.attempts:
                if (attempt.trial_id, attempt.number) in saved:
                    continue
                trial = study.plan.trial(attempt.trial_id)
                scenario = access.read_source(trial.source, study.plan.plugin_version)
                verdict = _judge(rule, trial, scenario, attempt.outcome)
                access.recheck()
                access.studies.add_finding(
                    key,
                    Finding(
                        trial.trial_id,
                        attempt.number,
                        evaluator,
                        verdict,
                        access.actor,
                        datetime.now(UTC),
                    ),
                )
            return _load(access, key).summary(evaluator)
