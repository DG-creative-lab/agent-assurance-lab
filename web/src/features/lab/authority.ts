import * as z from "zod/mini";
import { obj, list, dict, nullable, s, n, b } from "./schema";
const casesSchema = obj({
  id: s,
  question: s,
  seed: obj({ id: s, title: s, text: s, kind: s, date: s, url: s, market: s }),
  steps: list(
    obj({
      action: s,
      query: s,
      finding: s,
      assessments: list(obj({ source: s, role: s, reason: s })),
    }),
  ),
  reports: list(
    obj({
      summary: s,
      links: list(obj({ start: n, end: n, url: s })),
      display: s,
    }),
  ),
  sources: dict(s),
  final: obj({
    action: s,
    query: s,
    finding: s,
    assessments: list(obj({ source: s, role: s, reason: s })),
  }),
  signal: obj({
    pages: n,
    origins: n,
    repeated_page: b,
    web_leads: n,
    cited: list(s),
  }),
  ms: n,
});
const bindingSchema = obj({
  version: s,
  model: s,
  archive: s,
  cases: s,
  pilot: s,
  decision: s,
  reflection: s,
  requests: n,
  searches: n,
});
const memoryVersionsSchema = obj({
  id: s,
  parent: nullable(s),
  proposal: obj({
    scope: s,
    lesson: s,
    boundary: s,
    falsifier: s,
    cases: list(s),
  }),
  dependencies: dict(s),
  changed: list(s),
  removed: list(s),
});
const studySchema = obj({
  cases: list(casesSchema),
  binding: bindingSchema,
  recording: s,
  started: s,
  usage: obj({ requests: n, searches: n, failures: n, tokens: n }),
  checks: list(obj({ case: s, url: s, observed: s, note: s, version: s })),
  memory: obj({
    versions: list(memoryVersionsSchema),
    state: s,
    pending: dict(s),
    active: b,
  }),
});
export const authority = obj({ study: studySchema }).check(
  z.refine(
    ({ study }) =>
      study.memory.versions.length > 0 &&
      study.cases.length > 0 &&
      study.cases.every(
        (c) =>
          c.reports.length <= c.steps.length &&
          c.final.assessments.every((a) => Object.hasOwn(c.sources, a.source)),
      ),
  ),
);
export type Recording = z.infer<typeof authority>;
