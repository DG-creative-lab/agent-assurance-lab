import * as z from "zod/mini";
import {
  sameMembers,
  obj,
  list,
  dict,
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
      claim: s,
      start: s,
      menu: list(s),
      seed: s,
      split: s,
      market: s,
      anchors: list(s),
    }),
  ),
});
const reviewsSchema = obj({
  x: dict(obj({ action: s, reason: s, verdict: s, why: s })),
  y: dict(obj({ action: s, reason: s, verdict: s, why: s })),
});
// The failure study pairs both methods on each pass, reversing order on pass two.
const arms = ["ordinary", "falsify"] as const;
export const failureRounds = [1, 2] as const;
const round = z.literal(failureRounds);
const rowsSchema = obj({
  id: s,
  round,
  arm: z.enum(arms),
  action: s,
  plan: obj({ action: s, finding: s, quote: s, reason: s }),
  decision: obj({ finding: s, quote: s, reason: s, action: optional(s) }),
  finding: s,
  route: b,
  answer: b,
  passed: b,
  issues: list(s),
  missing: list(s),
});
const splitsChangesSchema = obj({
  corrected: list(list(z.union([n, s]))),
  regressed: list(list(z.union([n, s]))),
  changed: list(list(z.union([n, s]))),
  repeated: list(s),
  merchants: list(s),
  retest: b,
});
const splitsScoresOrdinarySchema = obj({
  trials: n,
  matched: n,
  eligible: n,
  answers: n,
  judged: n,
  wrong_decisive: n,
  unresolved: n,
  questions: n,
  opened: n,
  needed: n,
  hits: n,
  precision: rate,
  recall: rate,
  extra: n,
  skipped: n,
  wrong_source: n,
  flips: list(s),
  complete_quotes: n,
  unnecessary_questions: n,
  missed_questions: n,
  requests: n,
  tokens: n,
  failed: n,
  p95_ms: n,
});
const splitsSchema = obj({
  changes: splitsChangesSchema,
  queue: list(
    obj({
      id: s,
      issue: s,
      rounds: obj({ ordinary: list(round), falsify: list(round) }),
      persistent: b,
    }),
  ),
  scores: obj({
    ordinary: splitsScoresOrdinarySchema,
    falsify: splitsScoresOrdinarySchema,
  }),
});
const studySchema = obj({
  panel: panelSchema,
  reviews: reviewsSchema,
  targets: dict(obj({ action: s, verdict: s })),
  rows: list(rowsSchema),
  splits: dict(splitsSchema),
  instruction: s,
  usage: obj({ requests: n, tokens: n, failed: n, p95_ms: n }),
  release: s,
});

function validQueues({ panel, rows, splits }: z.infer<typeof studySchema>) {
  const splitByCase = new Map(panel.cases.map((c) => [c.id, c.split]));
  return Object.entries(splits).every(([split, { queue }]) =>
    queue.every(({ id, issue, rounds }) => {
      if (splitByCase.get(id) !== split) return false;
      if (!rounds.ordinary.length && !rounds.falsify.length) return false;
      // Use only the issues already reported by the host for this case.
      return arms.every((arm) => {
        const expected = rows
          .filter(
            (r) => r.id === id && r.arm === arm && r.issues.includes(issue),
          )
          .map((r) => r.round);
        return expected.length === 0
          ? rounds[arm].length === 0
          : sameMembers(expected, rounds[arm]);
      });
    }),
  );
}

export const failures = obj({ study: studySchema }).check(
  z.refine(({ study }) => {
    const { panel, rows, targets, splits } = study;
    const ids = panel.cases.map((c) => c.id);
    return (
      sameMembers(ids, Object.keys(targets)) &&
      validQueues(study) &&
      panel.cases.every(
        (c) =>
          Object.hasOwn(splits, c.split) &&
          [c.start, ...c.menu].every((id) => Object.hasOwn(panel.sources, id)),
      ) &&
      arms.every((arm) =>
        failureRounds.every((pass) =>
          sameMembers(
            ids,
            rows
              .filter((r) => r.arm === arm && r.round === pass)
              .map((r) => r.id),
          ),
        ),
      )
    );
  }),
);
export type Recording = z.infer<typeof failures>;
