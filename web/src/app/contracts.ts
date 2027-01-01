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
const entity = z.looseObject({ id: text });
export const stateSchema = z.looseObject({
  id: projectId,
  tenant: text,
  name: text,
  instructions: z.string(),
  revision: z.int().check(z.nonnegative()),
  chats: z.array(
    z.looseObject({
      id: text,
      name: text,
      messages: z.array(z.looseObject({ role: text, text: z.string() })),
    }),
  ),
  artefacts: z.array(
    z.looseObject({
      id: text,
      kind: text,
      data: z.record(z.string(), z.unknown()),
    }),
  ),
  files: z.array(entity),
});
const opened = z.object({
  state: stateSchema,
  workspace: z.looseObject({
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
  return post(prefix(scope) + action, body, z.unknown(), { headers });
}
