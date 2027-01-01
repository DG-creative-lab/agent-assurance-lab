import * as z from "zod/mini";
import type { Artefact } from "../chat/contracts";
const s = z.string(),
  n = z.int(),
  b = z.boolean(),
  maybe = z.nullish(s),
  count = z.nullish(n);
const origin = z.enum(["unknown", "research_probe", "shopper"]);
const merchant = z.looseObject({
  revision: s,
  permission: s,
  same_day: b,
  variant_confirmed: b,
});
export const observation = z.looseObject({
  id: s,
  assignment: s,
  repetition: n,
  retry_of: maybe,
  correction_of: maybe,
  parent: maybe,
  origin,
  permission: s,
  kind: s,
  reference: maybe,
  surface: s,
  market: s,
  question: s,
  captured: s,
  source_time: maybe,
  status: z.enum(["observed", "unavailable", "denied", "timed_out", "failed"]),
  reason: s,
  merchant: z.nullish(merchant),
  frame: s,
  inclusion_rule: s,
  prompt_family: s,
  limitations: s,
  locale: s,
  session: s,
  collector: s,
  recorded: s,
  artefact: maybe,
  probe: maybe,
});
export const approval = z.strictObject({
  id: s.check(z.minLength(1)),
  revision: n,
  approve: z.literal(true),
});
const probe = {
  channel: z.enum(["responses", "overview", "ai_mode"]),
  surface: s,
  provider: z.enum(["openai", "serpapi"]),
  question: s,
  target: s,
  market: s,
  target_in_prompt: b,
  model: maybe,
  conditions: s,
  cost: s,
  funding: z.enum(["personal", "own_key"]),
  repetition: n,
  free_only: z.optional(b),
};
export const proposal = z.looseObject({
  ...probe,
  id: s.check(z.minLength(1)),
});
const common = {
  id: s,
  actor: s,
  approved: s,
  elapsed_ms: z.nullish(z.number()),
  reason: maybe,
};
export const probeReceipt = z
  .looseObject({
    ...common,
    artefact: maybe,
    plan: z.looseObject(probe),
    status: z.enum([
      "pending",
      "failed",
      "unknown",
      "denied",
      "timed_out",
      "unavailable",
      "observed",
      "quarantined",
      "discarded",
    ]),
    usage: z.nullish(
      z.looseObject({
        requests: n,
        provider_ids: z.optional(z.array(s)),
        input_tokens: count,
        output_tokens: count,
        web_search_calls: count,
        completed_search_events: count,
        account_checks: count,
      }),
    ),
    quarantine: z.nullish(
      z.looseObject({
        capture: z.looseObject({ answer: s, citations: z.array(s) }),
      }),
    ),
    resolution: z.nullish(
      z.looseObject({
        decision: z.enum(["exclude", "retest"]),
        actor: s,
        recorded: s,
      }),
    ),
  })
  .check(
    z.refine(
      (row) =>
        row.status === "discarded" ||
        !row.usage ||
        row.usage.provider_ids !== undefined,
    ),
  );
const target = z.object({
  store: s,
  handle: s,
  variant_id: s,
  sku: s,
  country: s,
  currency: s,
});
export const lookup = z
  .looseObject({
    action: z.enum(["clarify", "hold", "request", "reuse", "preview", "read"]),
    reason: s,
    allow_current: z.optional(b),
    missing: z.optional(
      z.array(z.enum(["store", "handle", "sku", "variant_id"])),
    ),
    target: z.nullish(target),
    socket_timeout_seconds: count,
    id: maybe,
  })
  .check(
    z.refine(
      (p) =>
        !p.id ||
        (p.action === "read" && !!p.target && !!p.socket_timeout_seconds),
    ),
  );
export const collection = z
  .looseObject({
    ...common,
    artefact: s,
    plan: z.looseObject({ target }),
    status: z.enum([
      "observed",
      "pending",
      "discarded",
      "failed",
      "denied",
      "unknown",
      "timed_out",
      "unavailable",
    ]),
    offer: z.nullish(
      z.looseObject({
        title: s,
        currency: s,
        price: s,
        available: b,
        options: z.record(s, s),
        retrieved: s,
      }),
    ),
    check: z.nullish(z.looseObject({ same_day: b, meets: z.nullable(b) })),
    source_revision: maybe,
  })
  .check(
    z.refine((r) =>
      r.status === "observed" ? !!r.offer && !!r.check : !r.offer,
    ),
  );
export const traffic = z.object({
  site: s,
  start: s,
  end: s,
  rows: z.array(
    z.object({
      page: z.url({ protocol: /^https?$/ }),
      clicks: z.number(),
      impressions: z.number(),
    }),
  ),
});
export const sources = {
  observations: z.optional(z.array(observation)),
  collections: z.optional(z.array(collection)),
  probes: z.optional(z.array(probeReceipt)),
  quality: z.optional(
    z.record(
      s,
      z.looseObject({
        clean: maybe,
        sources: z.array(z.looseObject({ kind: s, files: z.array(s) })),
      }),
    ),
  ),
};
export type Attempt = z.infer<typeof observation>;
export type Collection = z.infer<typeof collection>;
export type Probe = z.infer<typeof proposal>;
export type ProbeInput = Partial<
  Pick<Probe, "question" | "market" | "channel" | "target">
>;
export type ProbeRow = z.infer<typeof probeReceipt>;
export type HistoryProps = {
  state: { artefacts: Artefact[] } & {
    [K in keyof typeof sources]?: z.infer<(typeof sources)[K]>;
  };
  openItem: (item: Artefact) => void;
};
export type Link = (event: Attempt, retry?: boolean) => void;
export type ProbeProps = HistoryProps & {
  start: (input: ProbeInput) => void;
  change: (
    action: "close-probe" | "resolve-probe",
    fields: Record<string, unknown>,
  ) => Promise<unknown>;
};
export type Read = <K extends keyof Responses>(
  action: K,
  body: unknown,
) => Promise<Responses[K]>;
type Responses = {
  "plan-probe": Probe;
  "plan-acquisition": z.infer<typeof lookup>;
  traffic: z.infer<typeof traffic>;
};
export type Submission = {
  kind: string;
  acquisition: Record<string, unknown>;
  capture: Record<string, string>;
  comparison?: Record<string, string>;
  shopify?: unknown;
  data?: unknown;
};
export type Execute = (
  id: string,
  headers?: Record<string, string>,
) => Promise<void>;
