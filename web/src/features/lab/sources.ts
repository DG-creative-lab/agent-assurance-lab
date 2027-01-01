import * as z from "zod/mini";
import { obj, list, s, n, b, rate, sameMembers } from "./schema";
const metrics = obj({
  n: n,
  review: n,
  hits: n,
  missed: n,
  extra: n,
  precision: rate,
  recall: rate,
  requests: n,
  uncertain: n,
  failed: n,
  input_tokens: n,
  output_tokens: n,
  p95_ms: z.null(),
});
const metricsWithLatency = obj({
  n: n,
  review: n,
  hits: n,
  missed: n,
  extra: n,
  precision: rate,
  recall: rate,
  requests: n,
  uncertain: n,
  failed: n,
  input_tokens: n,
  output_tokens: n,
  p95_ms: n,
});
const score = obj({
  tp: n,
  missed: n,
  extra: n,
  precision: rate,
  recall: rate,
});
const arms = obj({
  rules: metrics,
  minimal: metricsWithLatency,
  skill: metricsWithLatency,
  hybrid_minimal: metricsWithLatency,
  hybrid_skill: metricsWithLatency,
});
export const sources = obj({
  study: obj({
    protocol: s,
    policy: s,
    day: s,
    inputs: s,
    answers: n,
    target_answers: n,
    channels: obj({ ai_mode: n, mini: n, overview: n, terra: n }),
    baseline: obj({
      score: score,
      answers: n,
      pages: list(
        obj({
          page: s,
          url: s,
          expected: n,
          queued: n,
          misses: list(s),
          extras: list(s),
        }),
      ),
    }),
    candidate: obj({
      score: score,
      answers: n,
      pages: list(
        obj({
          page: s,
          url: s,
          expected: n,
          queued: n,
          misses: list(s),
          extras: list(s),
        }),
      ),
    }),
    revisions: obj({
      score: score,
      cases: list(
        obj({
          topic: s,
          before: obj({ url: s, product: s, text: s, captured: s }),
          after: s,
          material: b,
          outcome: s,
          queued: b,
        }),
      ),
      duplicates: n,
    }),
  }),
  claims: obj({
    policy: s,
    source: s,
    rows: list(obj({ topic: s, origin: s, claim: s, priority: s, reason: s })),
    score: score,
  }),
  holdout: obj({
    day: s,
    policy: s,
    policy_sha256: s,
    panel_sha256: s,
    products: list(
      obj({
        seller: s,
        product: s,
        url: s,
        label: s,
        reference: s,
        advertised: s,
        claim: s,
        trials: list(
          obj({ style: s, note: s, priority: s, reason: s, changed: b }),
        ),
      }),
    ),
    overall: obj({
      tp: n,
      missed: n,
      extra: n,
      precision: rate,
      recall: rate,
      stable_watch: n,
    }),
    styles: obj({
      compact: obj({
        tp: n,
        missed: n,
        extra: n,
        precision: rate,
        recall: rate,
        stable_watch: n,
      }),
      context: obj({
        tp: n,
        missed: n,
        extra: n,
        precision: rate,
        recall: rate,
        stable_watch: n,
      }),
    }),
    routing: obj({
      policy: s,
      score: score,
      answers: n,
      pages: list(
        obj({
          page: s,
          url: s,
          expected: n,
          queued: n,
          misses: list(s),
          extras: list(s),
          hints: list(s),
        }),
      ),
    }),
  }),
  hybrid: obj({
    report: obj({
      version: s,
      corpus: s,
      binding: obj({
        model: s,
        tool: s,
        baseline: s,
        minimal: s,
        skill: s,
        version: s,
        skill_sha256: s,
        schema: s,
      }),
      started: s,
      calls: list(
        obj({
          request: n,
          id: n,
          arm: s,
          input_tokens: n,
          output_tokens: n,
          ms: n,
          result: obj({ verdict: s, quote: s }),
        }),
      ),
      finished: s,
    }),
    analysis: obj({
      cases: list(
        obj({
          id: n,
          kind: s,
          family: s,
          input: obj({
            market: s,
            product: s,
            claim: s,
            previous: s,
            latest: s,
          }),
          expected: s,
          rule: s,
          deferred: b,
          decisions: obj({
            rules: s,
            minimal: s,
            hybrid_minimal: s,
            skill: s,
            hybrid_skill: s,
          }),
        }),
      ),
      scores: obj({
        all: arms,
        prices: arms,
        fictional: arms,
        deferred: arms,
        exploratory: obj({ without_value_shortcut: metricsWithLatency }),
      }),
    }),
  }),
}).check(
  z.refine(
    ({ study, holdout, hybrid }) =>
      sameMembers(
        study.baseline.pages.map((p) => p.page),
        holdout.routing.pages.map((p) => p.page),
      ) &&
      hybrid.analysis.cases.length > 0 &&
      hybrid.analysis.cases.every((c) =>
        ["minimal", "skill"].every(
          (arm) =>
            hybrid.report.calls.filter((r) => r.id === c.id && r.arm === arm)
              .length === 1,
        ),
      ),
  ),
);
export type Recording = z.infer<typeof sources>;
