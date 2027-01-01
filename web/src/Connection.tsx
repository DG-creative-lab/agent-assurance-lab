import {
  beginConnection,
  finishConnection,
  forgetConnection,
} from "./features/connection/api";
import React, { useEffect, useRef, useState } from "react";
import { ChevronDown, KeyRound, X, ArrowUpRight, Check } from "lucide-react";

export type ModelRoute = "personal" | "rules" | "openai" | "openrouter";
type Credential = { key?: string; handle?: string };
export type ConnectionConfig = {
  demo: boolean;
  personal: boolean;
  label: string;
};
export function useConnection() {
  const [route, setRoute] = useState<ModelRoute | null>(null);
  const credentials = useRef<Credential>({});
  function select(route: ModelRoute, credential: Credential = {}) {
    credentials.current = credential;
    setRoute(route);
  }
  function headers(source: ModelRoute) {
    const { key, handle } = credentials.current;
    return {
      "X-Model-Route": source,
      ...(key ? { Authorization: "Bearer " + key } : {}),
      ...(handle ? { "X-Connection": handle } : {}),
    };
  }
  useEffect(() => {
    const reset = () => {
      credentials.current = {};
      setRoute("rules");
    };
    window.addEventListener("pagehide", reset);
    return () => window.removeEventListener("pagehide", reset);
  }, []);
  return { route, select, headers, credentials };
}

function forget(token?: string) {
  if (token) forgetConnection(token).catch(() => {});
}

export function ModelPicker({
  connection,
  config,
  source,
  disabled,
}: {
  connection: ReturnType<typeof useConnection>;
  config: ConnectionConfig;
  source: ModelRoute;
  disabled: boolean;
}) {
  const modal = useRef<HTMLDialogElement>(null),
    input = useRef<HTMLInputElement>(null),
    cleanup = useRef<(() => void) | null>(null);
  const [provider, choose] = useState<"openai" | "openrouter">("openai"),
    [waiting, wait] = useState(false),
    [error, fail] = useState("");
  const labels = {
    rules: "Rules",
    personal: config.label,
    openai: config.label,
    openrouter: config.label,
  };
  const paid = source !== "rules";
  useEffect(() => () => cleanup.current?.(), []);
  function close() {
    cleanup.current?.();
    cleanup.current = null;
    wait(false);
    if (input.current) input.current.value = "";
    fail("");
    modal.current?.close();
  }
  function select(mode: ModelRoute, credential?: Credential) {
    forget(connection.credentials.current.handle);
    connection.select(mode, credential);
    close();
  }
  function submit(e: React.SyntheticEvent) {
    e.preventDefault();
    const key = input.current?.value.trim() ?? "";
    if (
      !/^sk-[a-zA-Z0-9_-]{30,512}$/.test(key) ||
      key.startsWith("sk-or-") !== (provider === "openrouter")
    ) {
      fail("Check the key and selected provider.");
      return;
    }
    select(provider, { key });
  }
  async function begin() {
    let cancelled = false,
      channel: BroadcastChannel | undefined,
      ticket: string | undefined,
      timer: ReturnType<typeof setTimeout> | undefined;
    cleanup.current = () => {
      cancelled = true;
      channel?.close();
      clearTimeout(timer);
      forget(ticket);
    };
    wait(true);
    fail("");
    function reject(message: string) {
      if (cancelled) return;
      cleanup.current?.();
      cleanup.current = null;
      wait(false);
      fail(message);
    }
    try {
      const link = await beginConnection();
      if (cancelled) {
        forget(link.ticket);
        return;
      }
      ticket = link.ticket;
      channel = new BroadcastChannel("research-" + link.channel);
      timer = setTimeout(
        () => reject("Connection timed out. Please try again."),
        300000,
      );
      channel.onmessage = async (event) => {
        channel?.close();
        const { code, state } = event.data || {};
        if (
          !ticket ||
          typeof code !== "string" ||
          typeof state !== "string" ||
          !code ||
          !state
        ) {
          reject("Connection cancelled.");
          return;
        }
        try {
          const result = await finishConnection({ ticket, state, code });
          if (cancelled) {
            forget(result.handle);
            return;
          }
          ticket = undefined;
          select("openrouter", { handle: result.handle });
        } catch (err) {
          reject(
            err instanceof Error ? err.message : "Connection unavailable.",
          );
        }
      };
      const popup = window.open(link.url, "_blank");
      if (popup) popup.opener = null;
      else reject("Allow pop-ups to connect OpenRouter.");
    } catch (err) {
      reject(err instanceof Error ? err.message : "Connection unavailable.");
    }
  }
  return (
    <>
      <button
        className="modelChoice"
        type="button"
        disabled={disabled}
        onClick={() => modal.current?.showModal()}
        aria-label={"Choose model · " + labels[source]}
      >
        {config.demo && !paid ? "Choose model" : labels[source]} <ChevronDown />
      </button>
      <dialog
        className="modelDialog"
        aria-label="Choose model"
        ref={modal}
        onCancel={close}
      >
        <header>
          <h3>Choose model</h3>
          <button aria-label="Close" type="button" onClick={close}>
            <X />
          </button>
        </header>
        <div className="modelBody">
          <button
            className="methodRow"
            type="button"
            onClick={() => select("rules")}
          >
            <span>
              <b>Rules</b>
              <small>Offline planning · No API charges</small>
            </span>
            {!paid && <Check />}
          </button>
          {config.personal && (
            <button
              className="methodRow"
              type="button"
              onClick={() => select("personal")}
            >
              <span>
                <b>{config.label}</b>
                <small>Personal OpenAI connection · Uses your credits</small>
              </span>
              {source === "personal" && <Check />}
            </button>
          )}
          {config.demo && (
            <>
              <h4>{config.label} · Bring your own key</h4>
              {paid ? (
                <div>
                  <p>
                    Connected through{" "}
                    {source === "openai" ? "OpenAI" : "OpenRouter"}. Your
                    account pays for live requests.
                  </p>
                  <button
                    className="accent"
                    type="button"
                    onClick={() => select("rules")}
                  >
                    Disconnect
                  </button>
                </div>
              ) : (
                <>
                  <p>
                    Live turns send the current request and planning fields to
                    your provider. Your account is billed. Manual keys stay in
                    this tab’s memory and go to the local server only on live
                    turns. Disconnect or reload to clear them.
                  </p>
                  <div className="states">
                    {(["openai", "openrouter"] as const).map((p) => (
                      <button
                        type="button"
                        key={p}
                        disabled={waiting}
                        aria-pressed={p === provider}
                        onClick={() => {
                          if (input.current) input.current.value = "";
                          fail("");
                          choose(p);
                        }}
                      >
                        {p === "openai" ? "OpenAI" : "OpenRouter"}
                      </button>
                    ))}
                  </div>
                  {provider === "openrouter" && (
                    <>
                      <button
                        type="button"
                        className="linkRouter"
                        disabled={waiting}
                        onClick={begin}
                      >
                        {waiting
                          ? "Waiting for approval…"
                          : "Connect OpenRouter"}{" "}
                        <ArrowUpRight />
                      </button>
                      <p>
                        Requests a one-hour connection with a $1 limit. Review
                        the terms in OpenRouter. You can also enter a key below.
                      </p>
                    </>
                  )}
                  <label>
                    API key
                    <input
                      type="password"
                      ref={input}
                      autoComplete="off"
                      autoCapitalize="none"
                      spellCheck="false"
                      disabled={waiting}
                      placeholder="Paste your key here"
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.stopPropagation();
                          submit(e);
                        }
                      }}
                    />
                  </label>
                  <button
                    type="button"
                    className="accent"
                    disabled={waiting}
                    onClick={submit}
                  >
                    <KeyRound /> Use my key
                  </button>
                </>
              )}
            </>
          )}
          {!config.demo && (
            <p>
              {config.personal
                ? "Live turns send your request and planning fields to OpenAI. Select Rules to stay offline."
                : "The personal OpenAI connection is unavailable. Check the private environment file."}
            </p>
          )}
          {error && <p role="alert">{error}</p>}
        </div>
      </dialog>
    </>
  );
}
