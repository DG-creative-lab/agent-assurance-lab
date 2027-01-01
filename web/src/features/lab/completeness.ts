import * as z from "zod/mini";
import { obj, list, dict, nullable, s, n, b } from "./schema";
import { panel, repeated, complete } from "./repeats";
const counts = obj({
  assigned: n,
  reads: n,
  tokens: n,
  complete: n,
  decisive: n,
  decisive_with_gaps: n,
  conflicts: n,
  review: n,
  quote_flags: n,
});
const trials = list(
  obj({
    found: list(s),
    missing: list(s),
    conflict: b,
    action: s,
    read_ids: list(s),
    tokens: n,
    quote_gaps: list(s),
  }),
);
export const completeness = obj({
  panel,
  saved: repeated,
  study: obj({
    version: s,
    policy: s,
    recording: s,
    requirements: dict(dict(nullable(s))),
    summary: obj({ short: counts, both: counts, prefix: counts }),
    groups: list(
      obj({
        topic: s,
        short: s,
        extended: s,
        trials: obj({ short: trials, both: trials, prefix: trials }),
      }),
    ),
    prior: list(
      obj({
        id: s,
        found: list(s),
        missing: list(s),
        conflict: b,
        verdicts: list(s),
      }),
    ),
  }),
}).check(
  z.refine(
    ({ panel, saved, study }) =>
      complete(panel, saved) &&
      study.groups.length > 0 &&
      study.groups.every(
        (group) =>
          Object.hasOwn(study.requirements, group.topic) &&
          Object.values(group.trials).every(
            (rounds) =>
              rounds.length > 0 &&
              rounds.every((trial, i) =>
                trial.read_ids.every((id) =>
                  saved.report.rows.some(
                    (row) => row.id === id && row.round === i + 1,
                  ),
                ),
              ),
          ),
      ),
  ),
);
export type Recording = z.infer<typeof completeness>;
