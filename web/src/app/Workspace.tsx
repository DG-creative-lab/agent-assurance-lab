import { useCallback, useEffect, useRef, useState } from "react";
import type { useIdentity } from "../Identity";
import type { useConnection } from "../Connection";
import { ApiError, validate } from "../shared/api";
import {
  request,
  type Action,
  openWorkspace,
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
