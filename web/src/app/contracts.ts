import {
  investigation,
  ledgers,
  readerPreview,
  evidencePreview,
  memory,
  validation,
} from "../features/evidence/contracts";
import {
  approval,
  lookup,
  proposal,
  traffic,
  sources,
  probeReceipt,
  collection,
} from "../features/sources/contracts";
import { evidenceHistory } from "../features/knowledge/contracts";
import {
  library,
  projectFile,
  settingsHistory,
  planSchema,
  productSchema,
  suggestionSchema,
} from "../features/chat/contracts";
import * as z from "zod/mini";
import { ApiError, post, validate } from "../shared/api";

const text = z.string().check(z.minLength(1));
const projectId = text.check(z.regex(/^[A-Za-z0-9_-]+$/));
const project = z.object({
  id: projectId,
  name: text,
  unavailable: z.optional(z.boolean()),
});
export type Project = z.infer<typeof project>;
const create = z.strictObject({ name: z.string(), instructions: z.string() });

export const projects = (signal?: AbortSignal) =>
  post("projects", {}, z.array(project), { readOnly: true, signal });
export const newProject = (values: z.infer<typeof create>) =>
  post("new-project", validate(create, values), project);

const fields = z.record(z.string(), text);

export const stateSchema = z.looseObject({
  id: projectId,
  tenant: text,
  name: text,
  instructions: z.string(),
  revision: z.int().check(z.nonnegative()),
  legacy_baseline: z.optional(z.int().check(z.positive())),
  ...library,
  ...evidenceHistory,
  ...sources,
  ...ledgers,
});
const context = text.check(z.regex(/^[a-f0-9]{64}$/));
const rights = z.object({
  context,
  settings: z.boolean(),
  prepare: z.boolean(),
  validate: z.boolean(),
  upload: z.boolean(),
  download: z.boolean(),
  export: z.boolean(),
});
const directory = z.object({
  tenant: projectId,
  expires: z.iso.datetime({ offset: true }),
  projects: z.array(
    z.object({ id: projectId, name: text, unavailable: z.boolean(), context }),
  ),
});
export type Directory = z.infer<typeof directory>;
export async function assigned(tenant: string, signal: AbortSignal) {
  const data = await post(
    "t/" + validate(projectId, tenant) + "/projects",
    {},
    directory,
    { readOnly: true, signal },
  );
  if (data.tenant !== tenant || Date.parse(data.expires) <= Date.now())
    throw new ApiError("denied", "Workspace unavailable.");
  return data;
}
const opened = z.object({
  state: stateSchema,
  workspace: z.looseObject({
    case: z.nullish(investigation),
    access: z.optional(rights),
    project: projectId,
    tenant: text,
    methods: z.array(text),
    options: fields,
    connection: z.object({
      demo: z.boolean(),
      personal: z.boolean(),
      label: text,
    }),
  }),
});
export type Opened = z.infer<typeof opened>;
const legacy = z.object({
  status: z.literal("unverified"),
  name: text,
  revision: z.int().check(z.positive()),
  files: z.int().check(z.nonnegative()),
  artefacts: z.int().check(z.nonnegative()),
  baseline: text.check(z.regex(/^[a-f0-9]{64}$/)),
});
export type Legacy = z.infer<typeof legacy>;
export const catalogueSchema = z.object({
  project: fields,
  platform: fields,
  actions: z.array(text),
  studies: z.array(
    z.object({
      id: text,
      subject: text,
      question: text,
      origin: text,
      mode: text,
      operations: z.array(text),
    }),
  ),
});
export type Catalogue = z.infer<typeof catalogueSchema>;
export type Scope = {
  project: string | null;
  tenant?: string;
  context?: string;
};
export function prefix(scope: Scope) {
  if (scope.context !== undefined)
    return (
      "t/" +
      validate(projectId, scope.tenant) +
      "/p/" +
      validate(projectId, scope.project) +
      "/" +
      validate(context, scope.context) +
      "/"
    );

  return scope.project === null
    ? "chats/"
    : "p/" + validate(projectId, scope.project) + "/";
}
export async function openWorkspace(scope: Scope, signal?: AbortSignal) {
  const result = await post(
    prefix(scope) + "open",
    {},
    z.union([opened, z.strictObject({ legacy })]),
    {
      readOnly: true,
      signal,
    },
  );
  if ("legacy" in result && scope.context !== undefined)
    throw new ApiError("denied", "Project needs migration.");
  return "legacy" in result ? result : checkedWorkspace(scope, result);
}
export function checkedWorkspace(scope: Scope, result: Opened) {
  const { workspace, state } = result;
  if (
    (scope.project !== null && state.id !== scope.project) ||
    state.id !== workspace.project ||
    state.tenant !== workspace.tenant ||
    workspace.access?.context !== scope.context ||
    (scope.tenant !== undefined && scope.tenant !== state.tenant)
  ) {
    throw new ApiError("denied", "This project is unavailable.");
  }
  return result;
}
export const catalogue = (scope: Scope, signal?: AbortSignal) =>
  post(prefix(scope) + "catalogue", {}, catalogueSchema, {
    readOnly: true,
    signal,
  });

const changed = z.looseObject({ state: stateSchema });
const updated = z.looseObject({ state: stateSchema, chat: z.nullable(text) });
const writes = {
  "upgrade-project": opened,
  "remember-check": z.object({ state: stateSchema, case: text }),
  "approve-reader": changed,
  "approve-evidence": changed,
  "validation-feedback": changed,
  "cite-probe": changed,
  "close-reader": changed,
  "close-evidence": changed,
  "approve-acquisition": z.object({ state: stateSchema, receipt: collection }),
  "approve-probe": z.object({ state: stateSchema, receipt: probeReceipt }),
  observe: z.looseObject({
    state: stateSchema,
    chat: z.nullish(text),
    artefact: z.nullish(text),
    duplicate: z.optional(z.boolean()),
  }),
  "close-probe": changed,
  "resolve-probe": changed,
  "close-acquisition": changed,
  "review-match": z.object({ state: stateSchema, preview: suggestionSchema }),
  "review-draft": changed,
  "save-belief": changed,
  "save-offer": changed,
  "propose-pattern": changed,
  "acknowledge-source": changed,
  message: updated,
  live: updated,
  "save-plan": updated,
  rename: updated,
  upload: updated,
  settings: updated,
};
export type Mutation = keyof typeof writes;
// Study-specific validation belongs to the lazy viewer. Keep raw protocol text for exact Python replay.
const payload = z.looseObject({});
const responses = {
  ...writes,
  "settings-history": settingsHistory,
  download: projectFile,
  export: z.object({ state: stateSchema }),
  catalogue: catalogueSchema,
  "plan-reader": readerPreview,
  "plan-evidence": evidencePreview,
  "validation-memory": memory,
  validate: validation,
  "plan-probe": proposal,
  traffic,
  "plan-acquisition": lookup,
  plan: planSchema,
  product: productSchema,
  suggest: suggestionSchema,
  "lab-release": payload,
  "lab-history": payload,
  "lab-recording": payload,
  lab: z.array(payload),
  routes: payload,
  study: text,
  replay: payload,
  memory: payload,
};
export type Action = keyof typeof responses;
type Results = { [K in Action]: z.infer<(typeof responses)[K]> };
const schemas: { [K in Action]: z.ZodMiniType<Results[K]> } = responses;
export type ResponseFor<K extends Action> = Results[K];
export type Client = <K extends Action>(
  action: K,
  body?: unknown,
  headers?: Record<string, string>,
) => Promise<ResponseFor<K>>;
export function request<K extends Action>(
  scope: Scope,
  action: K,
  body: unknown = {},
  headers?: Record<string, string>,
  signal?: AbortSignal,
): Promise<ResponseFor<K>> {
  if (!Object.hasOwn(responses, action))
    throw new ApiError("invalid", "Unknown workspace action");
  const schema: z.ZodMiniType<ResponseFor<K>> = schemas[action];
  const data = action.startsWith("approve-") ? validate(approval, body) : body;
  return post(prefix(scope) + action, data, schema, {
    headers,
    signal,
    readOnly: !Object.hasOwn(writes, action) && action !== "memory",
    preserveText: action === "study",
    encoded: action === "replay",
  });
}
