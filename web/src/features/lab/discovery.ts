import * as z from "zod/mini";
import { obj, list, dict, s, n, b } from "./schema";
const journeysRunsSchema = obj({
  round: n,
  case: s,
  chosen: list(s),
  action: s,
  quotes: dict(s),
  gaps: dict(list(s)),
  complete: b,
  correct: b,
  grounded: b,
  missing: list(s),
  extra: list(s),
  early: b,
  at_limit: b,
  lexical: list(s),
  top_one: b,
  top_two: b,
  catalogue: list(s),
  basis: list(s),
  calls: n,
  ms: n,
  tokens: n,
});
const journeysSchema = obj({
  task: obj({
    id: s,
    question: s,
    as_of: s,
    expected: s,
    anchors: dict(list(s)),
  }),
  runs: list(journeysRunsSchema),
});
const scoresSchema = obj({
  n: n,
  correct: n,
  complete: n,
  grounded: n,
  early: n,
  at_limit: n,
  top_one: n,
  top_two: n,
  tokens: n,
  calls: n,
  failed: n,
  extra: n,
  opens: n,
  single: n,
  p95_ms: n,
});
const studySchema = obj({
  binding: obj({
    version: s,
    corpus: s,
    model: s,
    prompt: s,
    schema: s,
    budget: n,
    limit: n,
  }),
  recording: s,
  started: s,
  documents: dict(
    obj({ id: s, title: s, text: s, kind: s, date: s, url: s, market: s }),
  ),
  journeys: list(journeysSchema),
  scores: list(scoresSchema),
  first_changes: list(s),
  action_changes: list(s),
  release: s,
});
export const discovery = obj({ study: studySchema }).check(
  z.refine(
    ({ study }) =>
      study.scores.length > 0 &&
      study.scores.every((v) => v.n === study.journeys.length) &&
      study.journeys.length > 0 &&
      study.journeys.every(
        (j) =>
          j.runs.length === study.scores.length &&
          j.runs.every(
            (r) =>
              r.case === j.task.id &&
              r.chosen.every((id) => Object.hasOwn(study.documents, id)),
          ),
      ),
  ),
);
export type Recording = z.infer<typeof discovery>;
