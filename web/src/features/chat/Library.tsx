import { useState } from "react";
import {
  ArrowUpRight,
  ChevronRight,
  Download,
  FileText,
  MessageSquareText,
  Plus,
} from "lucide-react";
import type { LibraryState, Artefact, PlanItem } from "./contracts";
import { readUpload } from "./projectFiles";
export type LibraryProps = {
  access?: { upload: boolean; download: boolean; prepare: boolean };
  state: LibraryState;
  tab: "chats" | "files" | "artefacts";
  goTab: (tab: LibraryProps["tab"]) => void;
  openChat: (id: string) => void;
  openItem: (item: Artefact) => void;
  upload: (file: { name: string; text: string }) => Promise<unknown>;
  downloadFile: (file: string) => Promise<void>;
  example: (() => void) | null;
};
export const stamp = (value: string) =>
  new Date(value).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
export const kind = (item: Artefact) =>
  item.kind === "plan"
    ? item.data.inputs.entry === "brief"
      ? "Campaign plan"
      : "Investigation plan"
    : "Investigation brief";

export function Library({
  access,
  state,
  tab,
  goTab,
  openChat,
  openItem,
  pin,
  canReuse,
  reuse,
  upload,
  downloadFile,
  example,
}: LibraryProps & {
  pin: (id: string) => void;
  canReuse: (item: PlanItem) => boolean;
  reuse: (item: PlanItem) => void;
}) {
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [preview, inspect] = useState<string | null>(null);
  async function addFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      await upload(await readUpload(file));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
    } finally {
      setBusy(false);
    }
  }
  const groups = [
    ["chats", "Chats", state.chats],
    ["files", "Knowledge files", state.files],
    ["artefacts", "Artefacts", state.artefacts],
  ] as const;
  return (
    <section className="library">
      <div className="ptabs">
        {groups.map(([k, label, items]) => (
          <button key={k} aria-pressed={tab === k} onClick={() => goTab(k)}>
            {label} <span>{items.length}</span>
          </button>
        ))}
      </div>
      {tab === "chats" && (
        <>
          {state.chats.map((c) => (
            <button
              className="libraryRow"
              key={c.id}
              onClick={() => openChat(c.id)}
            >
              <MessageSquareText />
              <b>{c.name}</b>
              <small>{stamp(c.updated)}</small>
              <ChevronRight />
            </button>
          ))}
          {!state.chats.length && (
            <p className="quiet">
              Start a chat above. Your conversations will stay in this project.
            </p>
          )}
          {example && (
            <button className="demoLink" onClick={example}>
              <FileText /> Explore the published Surface Pro case{" "}
              <ArrowUpRight />
            </button>
          )}
        </>
      )}
      {tab === "files" && (
        <>
          <div className="libraryIntro">
            <p>
              Attach one file to a new chat. The local planner reads labelled
              fields from text or JSON. Other content is for reference.
            </p>
            <label className="upload">
              <Plus /> {busy ? "Adding…" : "Add file"}
              <input
                type="file"
                aria-label="Add file"
                disabled={busy || access?.upload === false}
                onChange={addFile}
                accept=".md,.txt,.json,.csv"
              />
            </label>
          </div>
          <small>UTF-8 · TXT, MD, CSV or JSON · 250 KB per file</small>
          {error && <p role="alert">{error}</p>}
          {[...state.files].reverse().map((f) => (
            <div key={f.id}>
              <div className="libraryRow">
                <FileText />
                <button
                  className="filename"
                  onClick={() => inspect(preview === f.id ? null : f.id)}
                >
                  {f.name}
                </button>
                <small>
                  {stamp(f.created)}
                  {f.content.origin === "legacy" && " · Legacy baseline"}
                </small>
                <button
                  onClick={() => {
                    setError("");
                    downloadFile(f.id).catch((err: unknown) =>
                      setError(
                        err instanceof Error ? err.message : "Download failed.",
                      ),
                    );
                  }}
                  disabled={access?.download === false}
                  aria-label={"Download " + f.name}
                >
                  <Download />
                </button>
                <button
                  className="useFile"
                  disabled={access?.prepare === false}
                  onClick={() => pin(f.id)}
                >
                  Use in chat
                </button>
              </div>
              {preview === f.id && <pre>{f.text}</pre>}
            </div>
          ))}
        </>
      )}
      {tab === "artefacts" && (
        <>
          {!state.artefacts.length && (
            <p className="quiet">
              Plans and investigation briefs will appear here with a link to
              their original chat.
            </p>
          )}
          {[...state.artefacts].reverse().map((item) => (
            <div className="libraryRow" key={item.id}>
              <FileText />
              <button className="filename" onClick={() => openItem(item)}>
                <span>
                  {item.name}
                  <small>
                    {kind(item)} · {stamp(item.created)}
                  </small>
                </span>
              </button>
              <div className="itemActions">
                {item.kind === "plan" && canReuse(item) && (
                  <button className="useFile" onClick={() => reuse(item)}>
                    Use in new chat
                  </button>
                )}
                <button onClick={() => openChat(item.chat)}>
                  View chat <ArrowUpRight />
                </button>
              </div>
            </div>
          ))}
        </>
      )}
    </section>
  );
}
