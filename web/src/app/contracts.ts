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
  planSchema,
  productSchema,
  suggestionSchema,
} from "../features/chat/contracts";
import * as z from "zod/mini";
import { ApiError, post, validate } from "../shared/api";

const text = z.string().check(z.minLength(1));
const projectId = text.check(z.regex(/^[A-Za-z0-9_-]+$/));
const project = z.object({ id: projectId, name: text });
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
  ...library,
  ...evidenceHistory,
  ...sources,
  ...ledgers,
});
const opened = z.object({
  state: stateSchema,
  workspace: z.looseObject({
    case: z.nullish(investigation),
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
export type Scope = { project: string | null; tenant?: string };
export function prefix(scope: Scope) {
  return scope.project === null
    ? "chats/"
    : "p/" + validate(projectId, scope.project) + "/";
}
export async function openWorkspace(scope: Scope, signal?: AbortSignal) {
  const result = await post(prefix(scope) + "open", {}, opened, {
    readOnly: true,
    signal,
  });
  const { workspace, state } = result;
  if (
    (scope.project !== null && state.id !== scope.project) ||
    state.id !== workspace.project ||
    state.tenant !== workspace.tenant ||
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

// Retire as each feature moves its actions to its own schema. Never export an unchecked typed result.
export function legacyAction(
  scope: Scope,
  action: string,
  body: unknown = {},
  headers?: Record<string, string>,
) {
  if (!/^[a-z-]+$/.test(action))
    throw new ApiError("invalid", "Unknown workspace action");
  if (action === "catalogue") return catalogue(scope);
  const path = prefix(scope) + action;
  const read = { readOnly: true };
  switch (action) {
    // Replay compares Python JSON numerically and lexically, including integral floats.
    case "study":
      return post(path, body, text, { readOnly: true, preserveText: true });
    case "replay":
      return post(path, body, z.looseObject({}), {
        readOnly: true,
        encoded: true,
      });
    case "plan-reader":
      return post(path, body, readerPreview, read);
    case "plan-evidence":
      return post(path, body, evidencePreview, read);
    case "validation-memory":
      return post(path, body, memory, read);
    case "validate":
      return post(path, body, validation, read);
    case "remember-check":
      return post(path, body, z.object({ state: stateSchema, case: text }));
    case "approve-reader":
    case "approve-evidence":
      return post(
        path,
        validate(approval, body),
        z.looseObject({ state: stateSchema }),
        { headers },
      );
    case "validation-feedback":
    case "cite-probe":
    case "close-reader":
    case "close-evidence":
      return post(path, body, z.looseObject({ state: stateSchema }));
    case "plan-probe":
      return post(path, body, proposal, read);
    case "traffic":
      return post(path, body, traffic, read);
    case "plan-acquisition":
      return post(path, body, lookup, read);
    case "approve-acquisition":
      return post(
        path,
        validate(approval, body),
        z.object({ state: stateSchema, receipt: collection }),
      );
    case "approve-probe":
      return post(
        path,
        validate(approval, body),
        z.object({ state: stateSchema, receipt: probeReceipt }),
        { headers },
      );
    case "observe":
      return post(
        path,
        body,
        z.looseObject({
          state: stateSchema,
          chat: z.nullish(text),
          artefact: z.nullish(text),
          duplicate: z.optional(z.boolean()),
        }),
      );
    case "close-probe":
    case "resolve-probe":
    case "close-acquisition":
      return post(path, body, z.object({ state: stateSchema }));
    case "plan":
      return post(path, body, planSchema, read);
    case "product":
      return post(path, body, productSchema, read);
    case "suggest":
      return post(path, body, suggestionSchema, read);
    case "review-match":
      return post(
        path,
        body,
        z.object({ state: stateSchema, preview: suggestionSchema }),
      );
    case "review-draft":
    case "save-belief":
    case "save-offer":
    case "propose-pattern":
    case "acknowledge-source":
      return post(path, body, z.looseObject({ state: stateSchema }));
    case "message":
    case "live":
    case "save-plan":
    case "rename":
    case "upload":
    case "settings":
      return post(
        path,
        body,
        z.looseObject({ state: stateSchema, chat: z.nullable(text) }),
        { headers },
      );
    default:
      return post(path, body, z.unknown(), { headers });
  }
}
