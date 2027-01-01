import * as z from "zod/mini";
import { obj, list, nullable, optional, s, n } from "./schema";
const rowsSchema = obj({
  id: s,
  question: s,
  notes: list(s),
  expected: s,
  lookup: optional(s),
  later: optional(s),
  then: optional(s),
});
const roundsPathsSchema = obj({
  selective: list(
    obj({
      id: s,
      target: list(s),
      actual: list(s),
      calls: n,
      ms: n,
      tokens: n,
    }),
  ),
  stop: list(
    obj({
      id: s,
      target: list(s),
      actual: list(s),
      calls: n,
      ms: n,
      tokens: n,
    }),
  ),
  always: list(
    obj({
      id: s,
      target: list(s),
      actual: list(s),
      calls: n,
      ms: n,
      tokens: n,
    }),
  ),
});
const roundsCalibrationSchema = obj({
  n: n,
  failed: n,
  bins: list(
    obj({ low: n, n: n, forecast: nullable(n), observed: nullable(n) }),
  ),
  brier: n,
  sufficient: n,
  wrong: list(s),
  overconfident: list(s),
  underconfident: list(s),
});
const roundsScoresSelectiveSchema = obj({
  n: n,
  paths: n,
  final: n,
  errors: list(s),
  asked: list(s),
  wrong_ask: list(s),
  missed_ask: list(s),
  early_ask: list(s),
  late_ask: list(s),
  lookups: list(s),
  unnecessary: list(s),
  missed: list(s),
  wrong_answer: list(s),
  failed: list(s),
  calls: n,
  tokens: n,
  p95_ms: n,
});
const roundsScoresSchema = obj({
  selective: roundsScoresSelectiveSchema,
  stop: roundsScoresSelectiveSchema,
  always: roundsScoresSelectiveSchema,
});
const roundsSchema = obj({
  states: list(
    obj({
      id: s,
      result: obj({ choice: s, quote: s, sufficient_pct: n }),
      expected: s,
    }),
  ),
  paths: roundsPathsSchema,
  calibration: roundsCalibrationSchema,
  scores: roundsScoresSchema,
});
const merchantOutcomesSchema = obj({
  id: s,
  round: n,
  expected: s,
  verdict: s,
  grade: s,
  latest: s,
  claim: s,
  routes: obj({ original: s, scoped_change: s, full: s, delegate_changes: s }),
  direct: optional(obj({ id: s, latest: s, verdict: s, grade: s })),
});
const merchantTotalsOriginalSchema = obj({
  correct: n,
  wrong: n,
  appropriate: n,
  avoidable: n,
  unsupported: n,
  failed: n,
  bypassed: n,
  missing_bypassed: n,
});
const merchantTotalsSchema = obj({
  original: list(merchantTotalsOriginalSchema),
  scoped_change: list(merchantTotalsOriginalSchema),
  full: list(merchantTotalsOriginalSchema),
});
const studySchema = obj({
  binding: obj({
    version: s,
    corpus: s,
    model: s,
    prompt: s,
    schema: s,
    budget: n,
  }),
  recording: s,
  rows: list(rowsSchema),
  rounds: list(roundsSchema),
  questions: obj({
    ask_product: s,
    ask_market: s,
    ask_variant: s,
    ask_need: s,
  }),
  merchant: obj({
    outcomes: list(merchantOutcomesSchema),
    totals: merchantTotalsSchema,
  }),
  tokens: n,
  changes: list(s),
  release: s,
});
export const calibration = obj({ study: studySchema }).check(
  z.refine(
    ({ study }) =>
      study.rows.length > 0 &&
      study.rounds.length > 0 &&
      study.rounds.every((round) =>
        Object.values(round.paths).every(
          (paths) =>
            paths.length === study.rows.length &&
            paths.every((p, i) => p.id === study.rows[i]?.id),
        ),
      ),
  ),
);
export type Recording = z.infer<typeof calibration>;
