import * as z from "zod/mini";
const s = z.string(),
  n = z.int(),
  strings = z.array(s),
  maybe = z.nullish(s);
const mission = z.looseObject({
  question: s,
  surface: s,
  market: s,
  captured: s,
  target: s,
  mention: z.nullable(z.boolean()),
  origin: s,
});
const source = {
  file: s,
  brand: s,
  product: s,
  variant: s,
  seller: s,
  market: s,
  source: s,
  captured: s,
  review_by: s,
  offer: s,
  revision: s,
};
const offer = z.looseObject({ ...source, body: s, status: s });
const fact = z.looseObject({
  ...source,
  quote: s,
  role: s,
  same_day: z.boolean(),
  cited: z.boolean(),
});
const recorded = {
  id: s,
  status: s,
  recorded: s,
  actor: s,
  revision: n,
  previous: maybe,
  successor: maybe,
  initial: s,
  statement: s,
  challenge: s,
  issues: z.array(
    z.looseObject({
      reason: s,
      belief: maybe,
      file: maybe,
      replacement: maybe,
    }),
  ),
};
const belief = z.object({
  ...recorded,
  mission,
  case: s,
  facts: z.array(fact),
  remaining: strings,
  decision: s,
  draft: maybe,
});
const pattern = z.object({
  ...recorded,
  beliefs: z.array(z.looseObject({ id: s, revision: s })),
  pages: n,
  shared: n,
});
const draft = z.looseObject({
  id: s,
  revision: n,
  status: s,
  route: z.enum(["case", "pattern", "challenge"]),
  policy: s,
  trigger: s,
  reason: s,
  challenge: s,
  statement: s,
  case: s,
  evidence: z.record(s, z.unknown()),
  source: maybe,
  belief: maybe,
  replaces: maybe,
  decision: maybe,
  review: z.nullish(
    z.looseObject({ actor: s, choice: s, revision: n, note: s }),
  ),
});
const knowledge = z.looseObject({
  as_of: s,
  missions: z.record(s, mission),
  offers: z.record(s, offer),
  beliefs: z.record(s, belief),
  patterns: z.record(s, pattern),
  drafts: z.record(s, draft),
});
const reference = z.object({
  file: s,
  reason: s,
  ref: z.union([
    z.tuple([z.enum(["citation_reviews", "citation_checks"]), n]),
    z.tuple([z.literal("evidence_runs"), n, n]),
  ]),
});
const impacts = {
  discovery_only: z.nullish(strings),
  impacts: z.nullish(
    z.record(s, z.looseObject({ claims: z.array(reference), priority: s })),
  ),
};
const event = z.looseObject({
  ...impacts,
  trigger: s,
  status: s,
  label: s,
  at: s,
  actor: maybe,
  file: maybe,
  case: maybe,
  cases: z.nullish(strings),
  detail: maybe,
  formation: z.nullish(z.looseObject({ route: s, reason: s })),
  usage: z.nullish(z.looseObject({ requests: z.nullish(n) })),
  elapsed_ms: z.nullish(z.number()),
});
const check = z.looseObject({
  ...impacts,
  id: s,
  file: s,
  outcome: s,
  previous: maybe,
  product: maybe,
  captured: maybe,
  actor: maybe,
  recorded: s,
  policy: maybe,
  claim_policy: maybe,
});
export const historySchema = z.looseObject({
  revision: n,
  events: z.array(event),
  pending: z.array(z.object({ case: s, event: s })),
  source_files: z.record(s, s),
  current: strings,
  knowledge,
});

export type History = z.infer<typeof historySchema>;
export type SourceCheck = z.infer<typeof check>;
export type Reference = z.infer<typeof reference>;
export type Knowledge = History["knowledge"];
export type Offer = z.infer<typeof offer>;
export type Belief = z.infer<typeof belief>;
export type Pattern = z.infer<typeof pattern>;
export type KnowledgeDraft = z.infer<typeof draft>;
export type Mode = "offer" | "belief" | "pattern";
export type Prior = Partial<
  Pick<
    Belief,
    "id" | "case" | "statement" | "challenge" | "decision" | "facts"
  > &
    Pick<Pattern, "beliefs"> &
    Pick<Offer, Exclude<keyof typeof source, "revision"> | "body">
> & { draft?: string | boolean | null; fromDraft?: string };
export type Edit = (mode: Mode, prior?: Prior) => void;
export type Change = (
  action:
    | "acknowledge-source"
    | "review-draft"
    | "save-offer"
    | "save-belief"
    | "propose-pattern",
  fields: Record<string, unknown>,
) => Promise<unknown>;

const assessment = z.looseObject({ verdict: s, quote: maybe });
const review = z.looseObject({
  artefact: s,
  file: s,
  claim: s,
  verdict: s,
  quote: maybe,
});
const plan = z.looseObject({
  claim: s,
  file: maybe,
  sources: z.optional(z.array(z.looseObject({ file: s }))),
});
const reading = z.looseObject({
  artefact: s,
  plan,
  assessment: z.nullish(assessment),
});
const run = z.looseObject({
  artefact: s,
  plan,
  steps: z.optional(
    z.array(z.looseObject({ file: maybe, assessment: z.nullish(assessment) })),
  ),
  decision: z.nullish(z.looseObject({ action: s, reason: s })),
});
export const evidenceHistory = {
  source_checks: z.optional(z.array(check)),
  citation_reviews: z.optional(z.array(review)),
  citation_checks: z.optional(z.array(reading)),
  evidence_runs: z.optional(z.array(run)),
  validation_cases: z.optional(z.array(z.unknown())),
};
export type Ledgers = {
  [K in keyof typeof evidenceHistory]?: z.infer<(typeof evidenceHistory)[K]>;
};
export type Case = {
  id: string;
  kind: "investigation";
  data: {
    capture: {
      question: string;
      answer: string;
      market: string;
      captured: string;
      surface: string;
    };
    comparison: {
      target: string;
      seller?: string;
      expected_sku?: string;
      selected_sku?: string;
      quoted?: string;
      landed?: string;
      currency?: string;
      landing_date?: string;
    };
    acquisition?: { origin: string };
  };
};
export type ReviewState = Ledgers & {
  id: string;
  revision: number;
  files: Array<{ id: string; name: string; text: string; created: string }>;
  artefacts: Array<Case | { kind: "plan"; id: string }>;
};
export type ReviewProps = {
  state: ReviewState;
  log: History;
  page: string;
  go: (mode: "learning") => void;
  actions: string[];
  knowledgeFiles: () => void;
  visit: (name: string) => void;
  record: () => void;
  change: Change;
  openItem: (item: Case) => void;
};
