import * as z from "zod/mini";
import { obj, list, dict, nullable, s, n, b } from "./schema";
const ids = list(s);
const market = dict(obj({ price: n, hours: n }));
const route = obj({
  sources: ids,
  delivered: ids,
  feasible: ids,
  retained: ids,
  choice: s,
  best: s,
  hours: n,
  lost: n,
});
export const routes = obj({
  budget: n,
  source_map: dict(ids),
  offers: market,
  baseline: route,
  alternative: route,
  nominated: b,
  checks: list(obj({ budget: n, before: n, after: n })),
  adopt: b,
});
export const lab = list(
  obj({
    category: s,
    mission: s,
    condition: s,
    delivered: ids,
    chosen: s,
    opened: s,
    offers: dict(dict(s)),
    included: b,
    fit: b,
    handoff: b,
    title: s,
    owner: s,
    retest: s,
    recheck: s,
    eligible: n,
    matches: n,
  }),
);
const optionalHours = nullable(n);
const outcome = obj({
  requested: s,
  calls: ids,
  fallback: b,
  accessible: ids,
  found: ids,
  supplied: ids,
  evaluated: ids,
  retained: ids,
  choice: nullable(s),
  feasible: ids,
  hours: optionalHours,
  best: optionalHours,
  losses: obj({
    access: optionalHours,
    search: optionalHours,
    context: optionalHours,
    selection: optionalHours,
  }),
  regret: optionalHours,
  outcome: s,
});
const summary = obj({
  assigned: n,
  eligible: n,
  missed: n,
  abstained: n,
  fallback: n,
  mean_loss: optionalHours,
});
export const simulation = obj({
  protocol: s,
  environment: s,
  design: obj({ capacity: n, specialist: b, selection: s }),
  markets: dict(market),
  sources: dict(s),
  test_budgets: list(n),
  rotations: n,
  searches: n,
  cutoff: n,
  training: list(
    obj({ budget: n, Index: optionalHours, Specialist: optionalHours }),
  ),
  trials: list(
    obj({
      market: s,
      budget: n,
      rotation: n,
      results: obj({ Index: outcome, Specialist: outcome, Adaptive: outcome }),
    }),
  ),
  summary: obj({ Index: summary, Specialist: summary, Adaptive: summary }),
  improved: list(z.int()),
  regressed: list(z.int()),
  decision: s,
}).check(
  z.refine(
    (r) =>
      r.trials.length > 0 &&
      r.trials.every((t) => Object.hasOwn(r.markets, t.market)) &&
      Object.values(r.summary).every((v) => v.assigned === r.trials.length) &&
      [...r.improved, ...r.regressed].every(
        (i) => i >= 0 && i < r.trials.length,
      ),
  ),
);
export type SimulationResult = z.infer<typeof simulation>;
export type RouteResult = z.infer<typeof routes>;
export type Cases = z.infer<typeof lab>;
