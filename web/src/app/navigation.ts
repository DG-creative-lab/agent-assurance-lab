import { useEffect, useRef, useState } from "react";
import type { Project } from "./contracts";

export type Target =
  | { id: string; view: "project"; chat?: string }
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
      study: key || "inbox",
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

export function useNavigation(active: Target, initialChat: string | null) {
  const [mode, setMode] = useState<Mode>(active.view);
  const [menu, setMenu] = useState(false);
  const [editor, edit] = useState<Editor>("");
  const [chatId, setChat] = useState(initialChat);
  const navigation = useRef(0);
  useEffect(() => {
    if (mode === "lab") return;
    const path =
      mode === "learning"
        ? active.id === "new"
          ? "system"
          : active.id + "/memory"
        : active.id + (chatId ? "/" + chatId : "");
    history.replaceState(null, "", "#" + path);
  }, [active.id, mode, chatId]);
  function go(next: Mode) {
    navigation.current++;
    setMode(next);
    setMenu(false);
    window.scrollTo(0, 0);
  }
  return { mode, menu, setMenu, editor, edit, chatId, setChat, navigation, go };
}
