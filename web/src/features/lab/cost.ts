import * as z from "zod/mini";
import {
  sameMembers,
  obj,
  list,
  dict,
  nullable,
  optional,
  s,
  n,
  b,
  rate,
} from "./schema";
const panelSchema = obj({
  compiled: s,
  sources: dict(obj({ merchant: s, title: s, text: s, url: s, date: s })),
  cases: list(
    obj({
      id: s,
      market: s,
      claim: s,
      start: s,
      first: s,
      second: s,
      split: s,
    }),
  ),
});
const scenariosScoresSchema = obj({
  trials: n,
  matched: n,
  eligible: n,
  answers: n,
  visible_answers: n,
  full_answers: n,
  hits: n,
  opened: n,
  needed: n,
  precision: nullable(rate),
  recall: nullable(rate),
  extra: n,
  missed: n,
  failures: n,
  timeouts: n,
  questions: n,
  avoidable: n,
  uncertain: n,
  flips: list(s),
  p95_ms: n,
  requests: n,
  tokens: n,
  model_cost: n,
  lookup_cost: n,
  unsupported: n,
  extra_question: n,
  missed_question: n,
  delayed_question: n,
  total_cost: n,
});
const scenariosRowsSchema = obj({
  action: s,
  status: s,
  answer: obj({
    finding: s,
    reason: s,
    source: optional(s),
    quote: optional(s),
  }),
  choice: nullable(obj({ action: s, reason: s })),
  initial_answer: nullable(obj({ finding: s, reason: s, source: s, quote: s })),
  method: s,
  id: s,
  round: n,
  steps: list(s),
  requests: n,
  tokens: n,
  model_cost: n,
  lookup_cost: n,
  ms: n,
  finding: s,
  route: b,
  expected: s,
  wanted: s,
  correct: b,
  passed: b,
  visible_match: b,
  unsupported: b,
  missed_question: b,
  extra_question: b,
  delayed_question: b,
  full_match: b,
});
const count = z.int().check(z.nonnegative());
const amount = n.check(z.nonnegative());
const label = s.check(z.minLength(1));
const studySchema = obj({
  inputs: obj({
    model: label,
    recording: label,
    measured: obj({
      requests: count,
      input_tokens: count,
      output_tokens: count,
      p95_ms: amount,
    }),
  }),
  projection: obj({
    id: label,
    kind: label,
    assumptions: obj({
      rates: obj({ input: amount, output: amount, search: amount }),
      rate_source: label,
      methods: list(label),
      scenarios: list(label),
    }),
  }),
  assessment: obj({ id: label, evaluator: label, projection_id: label }),
  panel: panelSchema,
  targets: dict(obj({ action: s, before: s, after: s })),
  scenarios: dict(
    dict(
      obj({
        scores: dict(scenariosScoresSchema),
        rows: list(scenariosRowsSchema),
      }),
    ),
  ),
  quote: obj({ micro_usd: n, ms: n }),
  timeout_ms: n,
  rates: obj({ input: n, output: n, search: n }),
  usage: obj({ requests: n, tokens: n, failed: n, p95_ms: n, model_cost: n }),
  release: s,
});
export const cost = obj({ study: studySchema }).check(
  z.refine(({ study }) => {
    const { panel, targets, scenarios, assessment, projection } = study;
    if (
      assessment.projection_id !== projection.id ||
      !sameMembers(projection.assumptions.scenarios, Object.keys(scenarios))
    )
      return false;
    if (
      !sameMembers(
        panel.cases.map((c) => c.id),
        Object.keys(targets),
      ) ||
      !Object.keys(scenarios).length
    )
      return false;
    const splits = [...new Set(panel.cases.map((c) => c.split))];
    return Object.values(scenarios).every(
      (groups) =>
        sameMembers(splits, Object.keys(groups)) &&
        Object.entries(groups).every(([split, { rows, scores }]) => {
          const ids = panel.cases
            .filter((c) => c.split === split)
            .map((c) => c.id);
          return (
            sameMembers(projection.assumptions.methods, Object.keys(scores)) &&
            sameMembers(
              [...new Set(rows.map((r) => r.method))],
              Object.keys(scores),
            ) &&
            Object.entries(scores).every(([method, score]) => {
              const runs = rows.filter((r) => r.method === method);
              return (
                runs.length === score.trials &&
                [...new Set(runs.map((r) => r.round))].every((round) =>
                  sameMembers(
                    ids,
                    runs.filter((r) => r.round === round).map((r) => r.id),
                  ),
                )
              );
            })
          );
        }),
    );
  }),
);
export type Recording = z.infer<typeof cost>;
