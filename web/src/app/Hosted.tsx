import { useEffect, useMemo, useState } from "react";
import { useConnection } from "../Connection";
import { useIdentity, BrandStudio } from "../Identity";
import { assigned, type Directory } from "./contracts";
import { hostedBookmark, hostedHash } from "./navigation";
import { MessageDrafts } from "../features/chat/MessageDrafts";
import Workspace from "./Workspace";

type Visit = {
  directory: Directory;
  drafts: MessageDrafts;
  signal: AbortSignal;
  invalidate: () => void;
};

// Tenant selection never supplies authority. A switch destroys the entire previous
// workspace, including hidden Lab views, drafts, connection state and pending readers.
export default function Hosted() {
  const [visit, setVisit] = useState<Visit | null>(null);
  const [error, fail] = useState(false);
  useEffect(() => {
    let controller: AbortController | undefined;
    let current: Directory | undefined;
    let timer: number | undefined;
    function clear() {
      current = undefined;
      controller?.abort();
      window.clearTimeout(timer);
      setVisit(null);
    }
    function invalidate() {
      clear();
      fail(true);
    }
    function load() {
      clear();
      if (document.hidden) return;
      fail(false);
      const tenant = /^\/t\/([A-Za-z0-9_-]+)\/?$/.exec(location.pathname)?.[1];
      if (!tenant) return invalidate();
      controller = new AbortController();
      const { signal } = controller;
      assigned(tenant, signal)
        .then((directory) => {
          if (signal.aborted) return;
          const remaining = Date.parse(directory.expires) - Date.now();
          if (remaining <= 0) return invalidate();
          timer = window.setTimeout(
            invalidate,
            Math.min(remaining, 2147483647),
          );
          current = directory;
          setVisit({
            directory,
            signal,
            invalidate,
            drafts: new MessageDrafts(),
          });
        })
        .catch(() => {
          if (!signal.aborted) invalidate();
        });
    }
    // A file picker also restores focus. Preserve drafts if access is unchanged.
    async function refresh() {
      const previous = current;
      const signal = controller?.signal;
      if (!previous || !signal || signal.aborted || document.hidden) return;
      if (location.pathname.replace(/\/$/, "") !== "/t/" + previous.tenant)
        return load();
      try {
        const next = await assigned(previous.tenant, signal);
        if (
          !signal.aborted &&
          JSON.stringify(previous) !== JSON.stringify(next)
        )
          load();
      } catch {
        if (!signal.aborted) invalidate();
      }
    }
    load();
    window.addEventListener("focus", refresh);
    const events = ["popstate", "hashchange", "workspace-session-change"];
    for (const event of events) window.addEventListener(event, load);
    document.addEventListener("visibilitychange", load);
    window.addEventListener("pagehide", clear);
    function restore(event: PageTransitionEvent) {
      if (event.persisted) load();
    }
    window.addEventListener("pageshow", restore);
    return () => {
      clear();
      for (const event of events) window.removeEventListener(event, load);
      window.removeEventListener("focus", refresh);
      document.removeEventListener("visibilitychange", load);
      window.removeEventListener("pagehide", clear);
      window.removeEventListener("pageshow", restore);
    };
  }, []);
  if (error)
    return (
      <div className="wide" role="alert">
        Workspace unavailable. Check your session and reload.
      </div>
    );
  if (!visit)
    return (
      <div className="wide" role="status">
        Checking workspace access…
      </div>
    );
  return <AssignedWorkspace {...visit} />;
}

function AssignedWorkspace({ directory, signal, invalidate, drafts }: Visit) {
  const brand = useIdentity();
  const connection = useConnection();
  const { tenant, projects } = directory;
  const active = hostedBookmark(location.hash);
  const item = projects.find((p) => p.id === active?.id && !p.unavailable);
  const hosted = useMemo(
    () =>
      item ? { tenant, context: item.context, signal, invalidate } : undefined,
    [tenant, item, signal, invalidate],
  );
  const [names, rename] = useState(new Map<string, string>());
  if (!item || !active)
    return (
      <section className="wide">
        <h1>Projects</h1>
        {location.hash && <p role="alert">Project unavailable.</p>}
        {!projects.length && <p>No assigned projects.</p>}
        {projects.map((p) => (
          <button
            key={p.id}
            disabled={p.unavailable}
            onClick={() => {
              location.hash = hostedHash({ id: p.id, view: "project" });
            }}
          >
            {p.name}
          </button>
        ))}
      </section>
    );
  return (
    <>
      <Workspace
        key={item.context}
        drafts={drafts}
        active={active}
        projects={projects.map((p) => ({
          ...p,
          name: names.get(p.id) ?? p.name,
        }))}
        hosted={hosted}
        updateProject={(p) => {
          rename((old) =>
            old.get(p.id) === p.name ? old : new Map(old).set(p.id, p.name),
          );
        }}
        switchProject={(id, study) => {
          location.hash = hostedHash(
            study ? { id, view: "lab", study } : { id, view: "project" },
          );
        }}
        brand={brand}
        connection={connection}
      />
      {brand.studio && <BrandStudio brand={brand} />}
    </>
  );
}
