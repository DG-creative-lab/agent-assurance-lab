import { useEffect, useState } from "react";
import { useConnection } from "../Connection";
import { BrandStudio, useIdentity } from "../Identity";
import { projects, type Project } from "./contracts";
import { bookmark, publish, type Target } from "./navigation";
import { MessageDrafts } from "../features/chat/MessageDrafts";
import Workspace from "./Workspace";

type Directory =
  | { status: "loading" }
  | { status: "failed"; message: string }
  | { status: "ready"; items: Project[]; active: Target; visit: number };

export default function App() {
  const brand = useIdentity();
  const connection = useConnection();
  const [drafts] = useState(() => new MessageDrafts());
  const [directory, set] = useState<Directory>({ status: "loading" });
  useEffect(() => {
    let visit = 0;
    let controller: AbortController | undefined;
    function restore() {
      controller?.abort();
      controller = new AbortController();
      const { signal } = controller;
      const hash = location.hash;
      set({ status: "loading" });
      projects(signal)
        .then((items) => {
          if (signal.aborted || hash !== location.hash) return;
          const active = bookmark(hash, items);
          set({ status: "ready", items, active, visit: ++visit });
        })
        .catch((error: unknown) => {
          if (signal.aborted) return;
          drafts.clear();
          set({
            status: "failed",
            message:
              error instanceof Error
                ? error.message
                : "Unable to open project.",
          });
        });
    }
    // Both manual fragment changes and Back/Forward across distinct
    // bookmarks emit hashchange. In-app pushState does not.
    window.addEventListener("hashchange", restore);
    restore();
    return () => {
      controller?.abort();
      window.removeEventListener("hashchange", restore);
    };
  }, [drafts]);
  if (directory.status === "loading")
    return (
      <div className="wide" role="status">
        Opening workspace…
      </div>
    );
  if (directory.status === "failed")
    return (
      <div className="wide" role="alert">
        {directory.message}
      </div>
    );
  function updateProject({ id, name }: Project) {
    set((current) =>
      current.status === "ready"
        ? {
            ...current,
            items: [
              { id, name },
              ...current.items.filter((item) => item.id !== id),
            ],
          }
        : current,
    );
  }
  function switchProject(id: string, study?: string) {
    // Only New chat switches to standalone mode here. Bookmarks and
    // history never carry the instruction to discard a draft.
    const active: Target = study
      ? { id, view: "lab", study }
      : { id, view: "project", startFresh: id === "new" };
    publish(active);
    set((current) =>
      current.status === "ready" ? { ...current, active } : current,
    );
  }
  const { active, items } = directory;
  return (
    <>
      <Workspace
        key={JSON.stringify([directory.visit, active.id])}
        drafts={drafts}
        active={active}
        projects={items}
        {...{ updateProject, switchProject, brand, connection }}
      />
      {brand.studio && <BrandStudio brand={brand} />}
    </>
  );
}
