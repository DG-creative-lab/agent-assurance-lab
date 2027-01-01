import React, { useState, useRef, useEffect } from "react";
import { X } from "lucide-react";
import { stamp } from "./Library";
import type { ResponseFor } from "../../app/contracts";
export function EditDialog({
  type,
  initial,
  close,
  submit,
  loadHistory,
}: {
  type: "New project" | "Rename chat" | "Project settings";
  initial?: { name: string; instructions?: string } | null;
  close: () => void;
  loadHistory: () => Promise<ResponseFor<"settings-history">>;
  submit: (data: Record<string, FormDataEntryValue>) => Promise<void>;
}) {
  const [history, setHistory] = useState<
    ResponseFor<"settings-history">["history"] | null
  >(null);
  const dialog = useRef<HTMLDialogElement>(null),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  async function save(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    try {
      await submit(Object.fromEntries(new FormData(e.currentTarget)));
      close();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
      setBusy(false);
    }
  }
  return (
    <dialog ref={dialog} onCancel={close} aria-label={type}>
      <form onSubmit={save}>
        <header>
          <h3>{type}</h3>
          <button type="button" onClick={close} aria-label="Close">
            <X />
          </button>
        </header>
        <div className="body">
          <label>
            {type === "Rename chat" ? "Chat name" : "Project name"}
            <input
              autoFocus
              required
              maxLength={120}
              name="name"
              defaultValue={initial?.name || ""}
              placeholder={
                type === "Rename chat"
                  ? "Chat title"
                  : "e.g. Coffee discovery · UK"
              }
            />
          </label>
          {type !== "Rename chat" && (
            <>
              <label>
                Project context
                <textarea
                  name="instructions"
                  rows={6}
                  maxLength={4000}
                  defaultValue={initial?.instructions || ""}
                  placeholder={
                    "Product: House Decaf\nMarket: UK\nAudience: Original machine owners"
                  }
                />
              </label>
              <p>
                New chats use labelled fields as starting assumptions. Include
                Product, Market, Audience, Need, Restriction, Source or SKU.
                Only use public or sanitised information.
              </p>
              {type === "Project settings" && (
                <details
                  className="settingsHistory"
                  onToggle={async (event) => {
                    const panel = event.currentTarget;
                    setHistory(null);
                    if (!panel.open) return;
                    setError("");
                    try {
                      const data = await loadHistory();
                      if (panel.open) setHistory(data.history);
                    } catch (err) {
                      setError(
                        err instanceof Error
                          ? err.message
                          : "History unavailable.",
                      );
                    }
                  }}
                >
                  <summary>Settings history</summary>
                  {history
                    ?.slice()
                    .reverse()
                    .map((entry) => (
                      <section key={entry.revision}>
                        <strong>
                          Revision {entry.revision} · {entry.name}
                        </strong>
                        <p>
                          {stamp(entry.recorded)}
                          {entry.origin === "legacy" &&
                            " · Unverified before this baseline"}
                        </p>
                        <pre>{entry.instructions || "No instructions"}</pre>
                      </section>
                    ))}
                </details>
              )}
            </>
          )}
          {error && <p role="alert">{error}</p>}
        </div>
        <footer>
          <button type="button" onClick={close}>
            Cancel
          </button>
          <button className="accent" disabled={busy}>
            {type === "New project" ? "Create project" : "Save changes"}
          </button>
        </footer>
      </form>
    </dialog>
  );
}
