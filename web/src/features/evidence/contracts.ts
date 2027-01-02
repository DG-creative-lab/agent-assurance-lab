import * as z from "zod/mini";
import {
  observation,
  type Collection,
  type HistoryProps,
} from "../sources/contracts";
import type { LibraryState } from "../chat/contracts";
const s = z.string(),
  strings = z.array(s),
  n = z.number(),
  b = z.boolean(),
  maybe = z.nullish(s),
  flag = z.nullable(b),
  url = z.url({ protocol: /^https?$/ });
const offer = z.looseObject({
  store: s,
  country: s,
  retrieved: s,
  handle: s,
  title: s,
  variant_id: s,
  sku: s,
  available: b,
  options: z.record(s, s),
  price: s,
  currency: s,
});
const offerCheck = z.looseObject({
  same_day: b,
  option: flag,
  budget: flag,
  meets: flag,
});
export const investigation = z
  .looseObject({
    offer: z.nullable(offer),
    offer_check: z.nullable(offerCheck),
    offer_priority: b,
    capture: z.looseObject({
      surface: s,
      source: s,
      captured: s,
      market: s,
      question: s,
      answer: s,
      citations: strings,
      model: s,
      reference: s,
      context: s,
    }),
    comparison: z.looseObject({
      target: s,
      required: s,
      offered: s,
      expected_sku: s,
      selected_sku: s,
      currency: s,
      quoted: s,
      landed: s,
      destination: s,
      landing_date: s,
      seller: s,
      option: s,
      ceiling: s,
      feedback: s,
      change: s,
      expected_variant: s,
    }),
    mention: b,
    fit: flag,
    handoff: flag,
    delta: z.nullable(s),
    title: s,
    owner: s,
    alternative: s,
    retest: s,
    stop: s,
    inline_citations: z.optional(
      z.array(z.object({ start: z.int(), end: z.int(), url })),
    ),
    acquisition: z.optional(observation),
  })
  .check(z.refine((r) => !!r.offer === !!r.offer_check));
const verdict = z.enum(["supports", "contradicts", "insufficient"]);
const review = z.looseObject({
  claim: s,
  citation: s,
  file: s,
  quote: s,
  verdict,
  product: s,
  captured: s,
  review_by: s,
  source: url,
  verbatim: b,
  actor: s,
  recorded: s,
  artefact: s,
});
const procedure = {
  model: z.nullable(s),
  funding: s,
  tool: z.optional(s),
  skill: z.optional(s),
  skill_sha256: z.optional(s),
  engine: s,
};
// Terra with no eligible sources only asks for clarification locally.
// Keep preview checks separate from historical receipt compatibility.
function validBilling(
  plan: { engine: string; model: string | null; funding: string },
  hasSources: boolean,
) {
  if (plan.engine !== "literal" && plan.engine !== "terra") return false;
  if (plan.engine === "literal" || !hasSources)
    return plan.funding === "offline" && plan.model === null;
  return (
    (plan.funding === "personal" || plan.funding === "own_key") &&
    !!plan.model?.trim()
  );
}

// The host retains the plan by ID. Compare every shared field before showing
// the separate evidence copy, including the order of the source passages.
function matchesMetadata(
  fields: Record<string, z.ZodMiniType>,
  plan: Record<string, unknown>,
  evidence: Record<string, unknown>,
) {
  return Object.keys(fields).every((key) => plan[key] === evidence[key]);
}

const subject = { claim: s, market: s, product: s };
const readerContext = { ...subject, captured: s };
const reading = {
  ...procedure,
  ...readerContext,
  policy: s,
  citation: s,
  file: s,
};
export const readerPreview = z
  .looseObject({
    ...reading,
    id: s,
    evidence: z.looseObject({ ...readerContext, passage: s }),
  })
  .check(
    z.refine(
      (plan) =>
        validBilling(plan, true) &&
        matchesMetadata(readerContext, plan, plan.evidence),
    ),
  );
const source = { file: s, source: url, cited: b, captured: s, review_by: s };
const investigationContext = { ...subject, policy: s, remaining: n };
const multi = {
  ...procedure,
  ...investigationContext,
  sources: z.array(z.looseObject(source)),
};
export const evidencePreview = z
  .looseObject({
    ...multi,
    id: s,
    evidence: z.looseObject({
      ...investigationContext,
      sources: z.array(z.looseObject({ ...source, passage: s })),
    }),
  })
  .check(
    z.refine(
      ({ evidence, ...plan }) =>
        validBilling(plan, plan.sources.length > 0) &&
        matchesMetadata(investigationContext, plan, evidence) &&
        plan.sources.length === evidence.sources.length &&
        plan.sources.every((entry, i) => {
          const displayed = evidence.sources[i];
          return (
            displayed !== undefined && matchesMetadata(source, entry, displayed)
          );
        }),
    ),
  );
const assessment = z.looseObject({ verdict, reason: s, message: s, quote: s });
const recorded = {
  id: s,
  actor: z.optional(s),
  artefact: s,
  approved: s,
  status: s,
  reason: maybe,
  elapsed_ms: z.nullish(n),
  usage: z.nullish(
    z.looseObject({
      requests: n,
      input_tokens: z.nullish(n),
      output_tokens: z.nullish(n),
    }),
  ),
};
const check = z
  .looseObject({
    ...recorded,
    plan: z.looseObject(reading),
    assessment: z.nullish(assessment),
  })
  .check(z.refine((r) => (r.status === "assessed") === !!r.assessment));
const step = z.looseObject({
  file: s,
  action: s,
  status: s,
  assessment: z.nullish(assessment),
  reason: maybe,
});
const run = z
  .looseObject({
    ...recorded,
    plan: z.looseObject(multi),
    steps: z.optional(z.array(step)),
    decision: z.nullish(z.looseObject({ action: s, reason: s })),
  })
  .check(
    z.refine(
      (r) =>
        (r.steps ?? []).every((v, i) => v.file === r.plan.sources[i]?.file) &&
        (!["supports", "contradicts"].includes(r.decision?.action ?? "") ||
          (r.status === "completed" &&
            !!r.steps?.some(
              (v) => v.assessment?.verdict === r.decision?.action,
            ))),
    ),
  );
const claim = z.object({ product: s, market: s, sku: s, field: s, value: s });
const hint = z.nullish(z.looseObject({ status: s, expected: z.nullable(s) }));
const result = {
  action: s,
  policy: s,
  reason: s,
  checked: n,
  excluded: n,
  options: z.optional(strings),
  citations: z.array(
    z.looseObject({
      id: s,
      name: s,
      kind: s,
      source: s,
      product: s,
      market: s,
      sku: s,
      review_by: s,
      field: s,
      value: s,
    }),
  ),
};
export const validation = z.looseObject({
  ...result,
  stamp: maybe,
  prior: hint,
});
const episode = z.looseObject({
  id: s,
  actor: s,
  created: s,
  claim,
  stamp: s,
  result: z.looseObject(result),
  decision: s,
  observation: z.nullable(s),
  prediction: s,
});
const note = z.looseObject({
  id: s,
  actor: s,
  created: s,
  case: s,
  expected: s,
  reason: s,
  retest: z.nullable(s),
  outcome: z.nullable(s),
});
const comparison = { field: s, actual: s, expected: s };
export const memory = z.looseObject({
  statuses: z.record(s, z.looseObject({ fresh: b, current: s, hint })),
  regressions: z.array(z.looseObject({ ...comparison, case: s })),
  patterns: z.array(
    z.looseObject({ ...comparison, count: n, regressions: n, other: n }),
  ),
});
export const ledgers = {
  reader_limits: z.optional(z.object({ p95_ms: n, mean_tokens: n })),
  reader_comparisons: z.optional(z.record(s, s)),
  citation_reviews: z.optional(z.array(review)),
  citation_checks: z.optional(z.array(check)),
  evidence_runs: z.optional(z.array(run)),
  validation_cases: z.optional(z.array(episode)),
  validation_notes: z.optional(z.array(note)),
};
export type EvidenceState = LibraryState & {
  [K in keyof typeof ledgers]?: z.infer<(typeof ledgers)[K]>;
};
export type Claim = z.infer<typeof claim>;
export type Validation = z.infer<typeof validation>;
export type Memory = z.infer<typeof memory>;
export type Reading = z.infer<typeof check>;
export type Run = z.infer<typeof run>;
export type Report = z.infer<typeof investigation> & {
  key: string;
  parent?: string | null;
  chat?: string;
  corrected?: boolean;
  quality?: NonNullable<HistoryProps["state"]["quality"]>[string];
  runs: Run[];
  readings: (Reading & { comparison?: string })[];
  reviews: z.infer<typeof review>[];
  receipts: Collection[];
  retestNote?: string;
};
export type ReviewProps = {
  report: Report;
  files: LibraryState["files"];
  revision: number;
  api: <K extends keyof Preview>(
    action: K,
    body: unknown,
  ) => Promise<Preview[K]>;
  change: (
    action:
      | "upload"
      | "cite-probe"
      | "close-reader"
      | "close-evidence"
      | "approve-evidence"
      | "approve-reader",
    data: Record<string, unknown>,
    headers?: Record<string, string>,
  ) => Promise<{ state: LibraryState }>;
};
export type Preview = {
  "plan-reader": z.infer<typeof readerPreview>;
  "plan-evidence": z.infer<typeof evidencePreview>;
};

export type PreviewProps = Pick<ReviewProps, "revision" | "api" | "change"> & {
  report: Pick<Report, "key">;
};

export async function previewRead<K extends keyof Preview>(
  api: ReviewProps["api"],
  action: K,
  body: {
    revision: number;
    engine: "literal" | "terra";
    artefact: string;
    selection:
      | { claim: string; product: string }
      | { claim: string; file: string; citation: string };
  },
): Promise<Preview[K]> {
  const plan = await api(action, body);
  if (plan.engine !== body.engine)
    throw new Error("The preview used a different reader. Preview again.");
  return plan;
}
