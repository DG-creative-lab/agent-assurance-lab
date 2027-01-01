import { investigation } from "../evidence/contracts";
import * as z from "zod/mini";
const str = z.string();
const strings = z.array(str);
const title = { name: str, id: str };
const named = { ...title, created: str };
const route = z.looseObject({ name: str, reason: str, policy: str });
const scenario = z.looseObject({ text: str, kind: str });
const inputs = z.looseObject({
  method: str,
  product: str,
  market: str,
  entry: str,
  request: str,
  involvement: str,
  audience: str,
  need: str,
  sku: str,
  source: str,
  restriction: str,
  review_by: str,
});
export const planSchema = z.looseObject({
  inputs,
  method: str,
  questions: strings,
  scenarios: z.array(scenario),
  context_status: str,
  checks: strings,
  ready: z.boolean(),
  next: str,
  steps: strings,
  listing: z.nullish(z.looseObject({ seller: str, observed: str })),
});
export const productSchema = z.looseObject({
  title: str,
  source: z.url({ protocol: /^https?$/ }),
  seller: str,
  observed: str,
  variants: z.array(
    z.looseObject({
      id: str,
      variant: str,
      available: z.boolean(),
      sku: z.nullish(str),
      raw_price: z.union([str, z.number()]),
    }),
  ),
});
const proposal = z.looseObject({
  model: str,
  hypothesis: str,
  check: str,
  counterexample: str,
  constraint: z.nullish(str),
});
const message = z.looseObject({
  role: str,
  text: str,
  artefact: z.nullish(str),
  proposal: z.nullish(proposal),
});
const context = z.looseObject({
  route,
  origins: z.record(str, str),
  characters: z.int(),
  limit: z.int(),
  prior_messages: z.int(),
  revision: z.int(),
});
const chat = z.looseObject({
  ...title,
  updated: str,
  messages: z.array(message),
  context: z.nullish(context),
  plan: z.nullish(planSchema),
  file: z.nullable(str),
  basis: z.nullish(str),
});
const artefact = z.discriminatedUnion("kind", [
  z.looseObject({
    ...named,
    chat: str,
    kind: z.literal("plan"),
    data: planSchema,
  }),
  z.looseObject({
    ...named,
    chat: str,
    kind: z.literal("investigation"),
    parent: z.nullish(str),
    data: investigation,
  }),
]);
export const settingsHistory = z.object({
  revision: z.int().check(z.positive()),
  history: z
    .array(
      z.object({
        revision: z.int().check(z.positive()),
        name: str.check(z.minLength(1)),
        instructions: z.string(),
        origin: z.enum(["created", "edited", "legacy"]),
        recorded: str.check(z.minLength(1)),
      }),
    )
    .check(z.minLength(1)),
});
export type SettingsHistory = z.infer<typeof settingsHistory>;
export const projectFile = z.looseObject({
  ...named,
  text: str,
  content: z.object({
    origin: z.enum(["created", "legacy"]),
    revision: str.check(z.regex(/^[a-f0-9]{64}$/)),
    sha256: str.check(z.regex(/^[a-f0-9]{64}$/)),
    bytes: z.int().check(z.nonnegative()),
    format: str,
    project_revision: z.int().check(z.positive()),
  }),
});
export const library = {
  chats: z.array(chat),
  artefacts: z.array(artefact),
  files: z.array(projectFile),
};
export const suggestionSchema = z.object({
  route,
  excluded: z.int(),
  matches: z.array(
    z.object({
      ...named,
      kind: str,
      matched: strings,
      related: z.optional(strings),
      rank: z.int(),
      excerpt: str,
      fields: strings,
      start: z.int(),
      conflicts: strings,
      review_key: str,
      review: z.nullish(z.object({ value: str, at: str })),
    }),
  ),
});
export type Plan = z.infer<typeof planSchema>;
export type Artefact = z.infer<typeof artefact>;
export type PlanItem = Extract<Artefact, { kind: "plan" }>;
export type Chat = z.infer<typeof chat>;
export type SuggestionsData = z.infer<typeof suggestionSchema>;
export type Draft = {
  fields?: Partial<Plan["inputs"]>;
  plan?: Plan | null;
  product?: z.infer<typeof productSchema>;
  catalogue?: {
    example?: string;
    product?: unknown;
    observed?: FormDataEntryValue | null;
    url?: FormDataEntryValue | null;
  };
  variant?: string;
};
export type LibraryState = {
  [K in keyof typeof library]: z.infer<(typeof library)[K]>;
} & { name: string; instructions: string; revision: number };
export type ChatRequest = {
  text: string;
  entry: string;
  method: string;
  file: string | null;
  basis: string | null;
};
export type Search = Pick<ChatRequest, "text" | "method">;
export type Review = Search & { review_key: string; value: string | null };
