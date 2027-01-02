import { WorkspaceAccess } from "../shared/access";
import { useCallback, useEffect, useRef, useState } from "react";
import type { useIdentity } from "../Identity";
import { confirmsDelivery } from "../features/chat/delivery";
import type { MessageDrafts } from "../features/chat/MessageDrafts";
import type { ChatRequest } from "../features/chat/contracts";
import type { ModelRoute, useConnection } from "../Connection";
import { ApiError, validate } from "../shared/api";
import {
  request,
  type Action,
  type ResponseFor,
  openWorkspace,
  checkedWorkspace,
  type Legacy,
  stateSchema,
  type Opened,
  type Project,
} from "./contracts";
import { draftKey, type Target } from "./navigation";
import WorkspaceView from "./WorkspaceView";

export type WorkspaceProps = {
  active: Target;
  drafts: MessageDrafts;
  hosted?: {
    tenant: string;
    context: string;
    signal: AbortSignal;
    invalidate: () => void;
  };
  projects: Project[];
  updateProject: (p: Project) => void;
  switchProject: (id: string, study?: string) => void;
  brand: ReturnType<typeof useIdentity>;
  connection: ReturnType<typeof useConnection>;
};
type Load =
  | { status: "loading" }
  | { status: "failed"; message: string }
  | { status: "legacy"; legacy: Legacy; busy?: boolean; error?: string }
  | { status: "ready"; data: Opened };
export function checkRevision(current: Opened["state"], value: unknown) {
  return verifyRevision(current, validate(stateSchema, value));
}
function verifyRevision(current: Opened["state"], next: Opened["state"]) {
  if (next.id !== current.id || next.tenant !== current.tenant)
    throw new ApiError("denied", "This project is unavailable.");
  if (next.revision < current.revision)
    throw new ApiError(
      "conflict",
      "Project changed. Reload before continuing.",
    );
  return next;
}

export default function Workspace(props: WorkspaceProps) {
  const { active, drafts, hosted } = props;
  const project = !hosted && active.id === "new" ? null : active.id;
  const startFresh = active.view === "project" && active.startFresh;
  const [load, set] = useState<Load>({ status: "loading" });
  const current = useRef<Opened["state"] | null>(null);
  const mounted = useRef(false);
  useEffect(() => {
    mounted.current = true;
    const controller = new AbortController();
    openWorkspace(
      { project, tenant: hosted?.tenant, context: hosted?.context },
      controller.signal,
    )
      .then((data) => {
        if (controller.signal.aborted || hosted?.signal.aborted) return;
        if ("legacy" in data)
          return set({ status: "legacy", legacy: data.legacy });
        if (startFresh)
          drafts.edit(draftKey(data.state.tenant, data.state.id, null), "");
        current.current = data.state;
        set({ status: "ready", data });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted || hosted?.signal.aborted) return;
        if (error instanceof ApiError && error.kind === "denied") {
          drafts.clear();
          if (hosted) return hosted.invalidate();
        }
        set({
          status: "failed",
          message:
            error instanceof Error ? error.message : "Unable to open project.",
        });
      });
    return () => {
      mounted.current = false;
      controller.abort();
    };
  }, [project, drafts, hosted, startFresh]);

  const api = useCallback(
    async <K extends Action>(
      action: K,
      body?: unknown,
      headers?: Record<string, string>,
      confirm?: (response: ResponseFor<K>) => void,
    ) => {
      try {
        if (hosted && (headers || hosted.signal.aborted))
          throw new ApiError("cancelled", "Hosted work is offline.");
        const result = await request(
          { project, tenant: hosted?.tenant, context: hosted?.context },
          action,
          body,
          headers,
          hosted?.signal,
        );
        if (!hosted?.signal.aborted) confirm?.(result);
        if (!mounted.current || hosted?.signal.aborted)
          throw new ApiError("cancelled", "Project closed.");
        return result;
      } catch (error) {
        if (
          mounted.current &&
          error instanceof ApiError &&
          error.kind === "denied"
        ) {
          drafts.clear();
          if (hosted && !hosted.signal.aborted) hosted.invalidate();
          current.current = null;
          set({ status: "failed", message: error.message });
        }
        throw error;
      }
    },
    [project, drafts, hosted],
  );

  if (load.status === "loading")
    return (
      <div role="status" className="wide">
        Opening project…
      </div>
    );
  if (load.status === "failed")
    return (
      <div role="alert" className="wide">
        {load.message}
      </div>
    );
  if (load.status === "legacy") {
    const { legacy, error, busy } = load;
    const { projects, switchProject } = props;
    return (
      <section className="wide">
        <h2>Review unverified project history</h2>
        <p>
          {legacy.name} · Revision {legacy.revision} · {legacy.files} files ·{" "}
          {legacy.artefacts} artefacts
        </p>
        <p>
          This project predates content verification. Earlier settings and the
          original contents of saved items cannot be confirmed. Check the local
          files against your backup before continuing.
        </p>
        <p>
          Starting history keeps a copy of the old manifest and records the
          current settings and files as a baseline. Earlier decisions stay
          unverified.
        </p>
        {error && <p role="alert">{error}</p>}
        <button
          className="primary"
          disabled={busy}
          onClick={async () => {
            set({ status: "legacy", legacy, busy: true });
            try {
              const data = await api("upgrade-project", {
                baseline: legacy.baseline,
              });
              checkedWorkspace({ project }, data);
              if (data.state.legacy_baseline !== legacy.revision + 1)
                throw new ApiError(
                  "invalid",
                  "Reload to verify the new baseline.",
                );
              current.current = data.state;
              set({ status: "ready", data });
            } catch (err) {
              if (
                mounted.current &&
                !(err instanceof ApiError && err.kind === "denied")
              )
                set({
                  status: "legacy",
                  legacy,
                  error:
                    err instanceof Error
                      ? err.message
                      : "Unable to start history.",
                });
            }
          }}
        >
          Start history from current files
        </button>
        {projects
          .filter((p) => p.id !== project)
          .map((p) => (
            <button
              key={p.id}
              disabled={busy || p.unavailable}
              onClick={() => switchProject(p.id)}
            >
              {!p.unavailable && "Open "}
              {p.name}
            </button>
          ))}
      </section>
    );
  }
  const { state, workspace } = load.data;
  function apply(value: unknown) {
    if (!mounted.current || hosted?.signal.aborted || !current.current)
      throw new ApiError("cancelled", "Project closed.");
    const next = checkRevision(current.current, value);
    current.current = next;
    set({ status: "ready", data: { workspace, state: next } });
    if (project !== null) props.updateProject(next);
  }
  async function sendMessage(
    chat: string | null,
    { engine, ...fields }: ChatRequest & { engine: ModelRoute },
  ) {
    const delivered = drafts.onDelivery(draftKey(state.tenant, state.id, chat));
    const result = await api(
      engine === "rules" ? "message" : "live",
      { ...fields, chat, revision: state.revision },
      engine === "rules" ? undefined : props.connection.headers(engine),
      (response) => {
        // A confirmed send retires its own draft even after a workspace switch.
        // Only the still-mounted workspace can apply the returned state.
        verifyRevision(state, response.state);
        if (!confirmsDelivery(state, chat, fields.text, response))
          throw new ApiError(
            "unknown-outcome",
            "Check the conversation before sending again.",
          );
        delivered();
      },
    );
    apply(result.state);
    return result.chat;
  }
  const chat = active.view === "project" ? active.chat : null;
  const initialChat =
    chat && state.chats.some((c) => c.id === chat) ? chat : null;
  return (
    <WorkspaceAccess.Provider value={workspace.access}>
      <WorkspaceView
        {...props}
        {...{ workspace, state, initialChat, api, apply, sendMessage }}
      />
    </WorkspaceAccess.Provider>
  );
}
