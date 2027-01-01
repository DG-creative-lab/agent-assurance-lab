import { useEffect, useState } from "react";
import { useConnection } from "../Connection";
import { BrandStudio, useIdentity } from "../Identity";
import { projects, type Project } from "./contracts";
import { bookmark, type Target } from "./navigation";
import Workspace from "./Workspace";

type Directory =
  | { status: "loading" }
  | { status: "failed"; message: string }
  | { status: "ready"; items: Project[]; active: Target };

export default function App() {
  const brand = useIdentity();
  const connection = useConnection();
  const [directory, set] = useState<Directory>({ status: "loading" });
  useEffect(() => {
    const controller = new AbortController();
    projects(controller.signal)
      .then((items) => {
        if (!controller.signal.aborted)
          set({
            status: "ready",
            items,
            active: bookmark(location.hash, items),
          });
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted)
          set({
            status: "failed",
            message:
              error instanceof Error ? error.message : "Workspace unavailable.",
          });
      });
    return () => controller.abort();
  }, []);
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
    const active: Target = study
      ? { id, view: "lab", study }
      : { id, view: "project" };
    set((current) =>
      current.status === "ready" ? { ...current, active } : current,
    );
  }
  const { active, items } = directory;
  return (
    <>
      <Workspace
        key={active.id}
        active={active}
        projects={items}
        {...{ updateProject, switchProject, brand, connection }}
      />
      {brand.studio && <BrandStudio brand={brand} />}
    </>
  );
}
