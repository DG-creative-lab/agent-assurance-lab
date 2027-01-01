import { useCallback, useEffect, useRef, useState } from "react";
import type { useIdentity } from "../Identity";
import type { useConnection } from "../Connection";
import { ApiError, validate } from "../shared/api";
import {
  request,
  type Action,
  openWorkspace,
  checkedWorkspace,
  type Legacy,
  stateSchema,
  type Opened,
  type Project,
} from "./contracts";
import type { Target } from "./navigation";
import WorkspaceView from "./WorkspaceView";

export type WorkspaceProps = {
  active: Target;
  drafts: Map<string, string>;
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
  const next = validate(stateSchema, value);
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
  const { active, drafts } = props;
  const project = active.id === "new" ? null : active.id;
  const [load, set] = useState<Load>({ status: "loading" });
  const current = useRef<Opened["state"] | null>(null);
  const mounted = useRef(false);
  useEffect(() => {
    mounted.current = true;
    const controller = new AbortController();
    openWorkspace({ project }, controller.signal)
      .then((data) => {
        if (controller.signal.aborted) return;
        if ("legacy" in data)
          return set({ status: "legacy", legacy: data.legacy });
        current.current = data.state;
        set({ status: "ready", data });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        if (error instanceof ApiError && error.kind === "denied")
          drafts.clear();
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
  }, [project, drafts]);

  const api = useCallback(
    async <K extends Action>(
      action: K,
      body?: unknown,
      headers?: Record<string, string>,
    ) => {
      try {
        const result = await request({ project }, action, body, headers);
        if (!mounted.current)
          throw new ApiError("cancelled", "Project closed.");
        return result;
      } catch (error) {
        if (
          mounted.current &&
          error instanceof ApiError &&
          error.kind === "denied"
        ) {
          drafts.clear();
          current.current = null;
          set({ status: "failed", message: error.message });
        }
        throw error;
      }
    },
    [project, drafts],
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
    if (!mounted.current || !current.current)
      throw new ApiError("cancelled", "Project closed.");
    const next = checkRevision(current.current, value);
    current.current = next;
    set({ status: "ready", data: { workspace, state: next } });
    if (project !== null) props.updateProject(next);
  }
  const chat = active.view === "project" ? active.chat : null;
  const initialChat =
    chat && state.chats.some((c) => c.id === chat) ? chat : null;
  return (
    <WorkspaceView
      {...props}
      {...{ workspace, state, initialChat, api, apply }}
    />
  );
}
