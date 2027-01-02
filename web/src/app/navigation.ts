import { useLayoutEffect, useRef, useState } from "react";
import type { Project } from "./contracts";

export type Target =
  | { id: string; view: "project"; chat?: string; startFresh?: boolean }
  | { id: string; view: "learning" }
  | { id: string; view: "lab"; study: string };
export type Mode = Target["view"] | "case" | "retest" | "plan" | "sources";
export type Editor = "New project" | "Project settings" | "Rename chat" | "";

export function bookmark(hash: string, projects: Project[]): Target {
  const [id, key, project] = hash.slice(1).split("/");
  const available = (value?: string) =>
    projects.find((p) => p.id === value && !p.unavailable)?.id;
  if (id === "lab")
    return {
      id: available(project) ?? "new",
      view: "lab",
      study:
        key && !/^[a-zA-Z0-9_-]+$/.test(key) ? "unavailable" : key || "inbox",
    };
  if (id === "system") return { id: "new", view: "learning" };
  const found = available(id);
  if (found && key === "memory") return { id: found, view: "learning" };
  return {
    id: found ?? "new",
    view: "project",
    chat: found || id === "new" ? key : undefined,
  };
}

export function fragment(target: Target) {
  if (target.view === "lab")
    return (
      "#lab/" +
      encodeURIComponent(target.study) +
      (target.id === "new" ? "" : "/" + target.id)
    );
  if (target.view === "learning")
    return target.id === "new" ? "#system" : "#" + target.id + "/memory";
  return "#" + target.id + (target.chat ? "/" + target.chat : "");
}

// Only record addressable views. Initial loads may canonicalise an invalid
// bookmark, but must not add a second entry when traversing browser history.
export function publish(target: Target, replace = false, format = fragment) {
  const hash = format(target);
  if (hash === location.hash) return;
  if (replace) history.replaceState(null, "", hash);
  else history.pushState(null, "", hash);
}

export function draftKey(tenant: string, project: string, chat: string | null) {
  return JSON.stringify([tenant, project, chat]);
}

export function hostedHash(target: Target) {
  const base = "#p/" + target.id;
  if (target.view === "lab")
    return base + "/lab/" + encodeURIComponent(target.study);
  if (target.view === "learning") return base + "/memory";
  return target.chat ? base + "/chat/" + encodeURIComponent(target.chat) : base;
}

// Hosted routes have no standalone fallback. Preserve earlier project and Lab links.
export function hostedBookmark(hash: string): Target | null {
  const parts = hash.slice(1).split("/");
  if (parts[0] === "p" && parts.length > 1) {
    const [, id, view, key] = parts;
    if (!id) return null;
    if (parts.length === 2) return { id, view: "project" };
    if (parts.length === 3 && view === "memory")
      return { id, view: "learning" };
    if (parts.length !== 4 || !key) return null;
    try {
      if (view === "lab") return { id, view, study: decodeURIComponent(key) };
      if (view === "chat")
        return { id, view: "project", chat: decodeURIComponent(key) };
    } catch {
      return null;
    }
    return null;
  }
  const [id, key, project] = parts;
  if (!id) return null;
  if (id === "lab" && project && parts.length === 3)
    return { id: project, view: "lab", study: key || "inbox" };
  if (parts.length > 2) return null;
  return key === "memory"
    ? { id, view: "learning" }
    : { id, view: "project", chat: key };
}

export function useNavigation(
  active: Target,
  initialChat: string | null,
  hosted = false,
) {
  const [mode, setMode] = useState<Mode>(active.view);
  const [study, setStudy] = useState(
    active.view === "lab" ? active.study : "inbox",
  );
  const [menu, setMenu] = useState(false);
  const [editor, edit] = useState<Editor>("");
  const [chatId, setChat] = useState(initialChat);
  const navigation = useRef(0);
  // A history restore unmounts this workspace, even when the project ID
  // stays the same. Invalidate outstanding navigation before the next paint.
  useLayoutEffect(
    () => () => {
      navigation.current++;
    },
    [],
  );
  function captureNavigation() {
    const version = navigation.current;
    const hash = location.hash;
    return () => version === navigation.current && hash === location.hash;
  }
  const initial = useRef(true);
  useLayoutEffect(() => {
    const { id } = active;
    const target: Target =
      mode === "lab"
        ? { id, view: "lab", study }
        : mode === "learning"
          ? { id, view: "learning" }
          : { id, view: "project", chat: chatId ?? undefined };
    publish(target, initial.current, hosted ? hostedHash : fragment);
    initial.current = false;
  }, [active, mode, study, chatId, hosted]);
  function go(next: Mode) {
    navigation.current++;
    setMode(next);
    setMenu(false);
    window.scrollTo(0, 0);
  }
  return {
    mode,
    study,
    setStudy,
    menu,
    setMenu,
    editor,
    edit,
    chatId,
    setChat,
    captureNavigation,
    go,
  };
}
