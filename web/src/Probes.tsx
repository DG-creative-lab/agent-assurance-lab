import type {
  Probe,
  ProbeInput,
  ProbeProps,
  Read,
  Execute,
} from "./features/sources/contracts";
import React, { useEffect, useRef, useState } from "react";
import { ArrowRight, Search, X, ArrowUpRight } from "lucide-react";
import { Tess } from "./Identity";
import { HeldAnswer } from "./Quality";
import "./probes.css";

const surfaces = {
  responses: "OpenAI Responses API",
  overview: "Google AI Overview",
  ai_mode: "Google AI Mode",
};

function sourceName(url: string) {
  try {
    return new URL(url).hostname;
  } catch {
    return "Source";
  }
}

export function Answer({
  report,
}: {
  report: {
    capture: { answer: string; citations: string[] };
    quality?: { clean?: string | null };
    inline_citations?: { start: number; end: number; url: string }[];
  };
}) {
  const { capture, inline_citations: links = [] } = report;
  if (!links.length)
    return <p className="answer">{report.quality?.clean ?? capture.answer}</p>;
  const chars = Array.from(capture.answer);
  const parts = [];
  let cursor = 0;
  for (const { start, end, url } of [...links].sort(
    (a, b) => a.start - b.start,
  )) {
    if (
      start < cursor ||
      end > chars.length ||
      !capture.citations.includes(url)
    )
      continue;
    parts.push(chars.slice(cursor, start).join(""));
    parts.push(
      <a key={start} href={url} target="_blank" rel="noreferrer">
        {sourceName(url)}
        <ArrowUpRight />
      </a>,
    );
    cursor = end;
  }
  return (
    <p className="answer">
      {parts}
      {chars.slice(cursor).join("")}
    </p>
  );
}

export function ProbeDialog({
  initial,
  close,
  api,
  revision,
  chat,
  execute,
}: {
  initial: ProbeInput;
  close: () => void;
  api: Read;
  revision: number;
  chat: string | null;
  execute: Execute;
}) {
  const inFlight = useRef(false),
    dialog = useRef<HTMLDialogElement>(null),
    secret = useRef<HTMLInputElement>(null);
  const [draft, edit] = useState({
    channel: initial.channel || "responses",
    question: initial.question || "",
    market: initial.market || "",
    target: initial.target || "",
  });
  const [plan, preview] = useState<Probe | null>(null),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  function field(name: keyof typeof draft) {
    return {
      value: draft[name],
      onChange: (
        e: React.ChangeEvent<
          HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement
        >,
      ) => edit({ ...draft, [name]: e.target.value }),
    };
  }
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (inFlight.current) return;
    inFlight.current = true;
    wait(true);
    fail("");
    try {
      if (!plan)
        preview(await api("plan-probe", { revision, chat, probe: draft }));
      else {
        let headers;
        if (plan.funding === "own_key") {
          if (!secret.current) return;
          const value = secret.current.value.trim();
          secret.current.value = "";
          headers = {
            "X-Model-Route": plan.provider,
            Authorization: "Bearer " + value,
          };
        }
        await execute(plan.id, headers);
      }
    } catch (err) {
      fail(
        (err instanceof Error ? err.message : "Unavailable") +
          (plan ? " Check Sources before trying again." : ""),
      );
      preview(null);
    } finally {
      inFlight.current = false;
      wait(false);
    }
  }
  return (
    <dialog
      className="probe-dialog"
      ref={dialog}
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
      aria-label="Research probe"
    >
      <form onSubmit={submit}>
        <header>
          <h3>
            <Tess phase={busy ? (plan ? "searching" : "thinking") : "ready"} />
            Research probe
          </h3>
          <button
            type="button"
            aria-label="Close probe"
            disabled={busy}
            onClick={close}
          >
            <X />
          </button>
        </header>
        <div className="body">
          {!plan ? (
            <>
              <p>
                Test one question on one surface. Use public wording only.
                Previewing stays local.
              </p>
              <label>
                Research surface
                <select {...field("channel")}>
                  {Object.entries(surfaces).map(([id, label]) => (
                    <option key={id} value={id}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Question to send
                <textarea
                  {...field("question")}
                  maxLength={600}
                  rows={3}
                  required
                  placeholder="Which decaf pods fit an Original machine?"
                />
              </label>
              <div className="pair">
                <label>
                  Local mention target
                  <input
                    {...field("target")}
                    maxLength={120}
                    required
                    placeholder="Product or brand"
                  />
                </label>
                <label>
                  Country
                  <input {...field("market")} required placeholder="GB" />
                </label>
              </div>
              <p>
                The target is used for local scoring. Keep it out of the
                question for an unprompted mention test.
              </p>
            </>
          ) : (
            <>
              <div className="kicker">
                {plan.surface} · {plan.market} · Run {plan.repetition}
              </div>
              <blockquote>{plan.question}</blockquote>
              <p>
                {plan.model && plan.model + " · "}
                {plan.conditions}
              </p>
              <p>
                {plan.provider === "openai"
                  ? "This tests an API model. A consumer ChatGPT session may answer differently."
                  : "SerpApi collects a Google result. A missing AI answer is recorded separately."}
              </p>
              <p>
                Target · {plan.target}
                {plan.target_in_prompt
                  ? " · Named in the question"
                  : " · Scored locally"}
              </p>
              <h3>Before sending</h3>
              <p>
                {plan.cost}{" "}
                {plan.provider === "serpapi"
                  ? plan.free_only
                    ? "Free plan only. Tess checks your remaining quota before searching."
                    : "Your quota or paid balance may be used."
                  : ""}
              </p>
              <p>
                The question and country go to{" "}
                {plan.provider === "openai"
                  ? "OpenAI with web search"
                  : "SerpApi for Google Search"}
                . Project files and chat history stay local. Approve only
                public, permitted research.
              </p>
              {plan.funding === "personal" ? (
                <p>
                  Uses the personal workspace’s configured{" "}
                  {plan.provider === "openai" ? "OpenAI" : "SerpApi"} key.
                </p>
              ) : (
                <>
                  <label>
                    Your {plan.provider === "openai" ? "OpenAI" : "SerpApi"} API
                    key
                    <input
                      type="password"
                      ref={secret}
                      required
                      autoComplete="off"
                      spellCheck="false"
                    />
                  </label>
                  <p>
                    Use only on your own trusted local instance. Your key goes
                    to the local server for this request and is excluded from
                    the saved receipt.
                  </p>
                </>
              )}
            </>
          )}
          {error && <p role="alert">{error}</p>}
        </div>
        <footer>
          <button
            type="button"
            disabled={busy}
            onClick={() => (plan ? preview(null) : close())}
          >
            {plan ? "Edit" : "Cancel"}
          </button>
          <button className="accent" disabled={busy}>
            {busy ? "Working…" : plan ? "Approve one probe" : "Preview probe"}
            <ArrowRight />
          </button>
        </footer>
      </form>
    </dialog>
  );
}

const status = {
  observed: "Observed",
  quarantined: "Needs review",
  pending: "Pending",
  discarded: "Result discarded",
  failed: "Failed",
  unknown: "Outcome unknown",
  denied: "Access denied",
  timed_out: "Timed out",
  unavailable: "No AI answer",
};

export function ProbeHistory({
  state,
  openItem,
  start,
  change,
}: Omit<ProbeProps, "start"> & { start: ProbeProps["start"] | null }) {
  const [error, fail] = useState("");
  const items = new Map(state.artefacts.map((a) => [a.id, a]));
  async function close(id: string) {
    try {
      await change("close-probe", { id });
      fail("");
    } catch (e) {
      fail(e instanceof Error ? e.message : "Unavailable");
    }
  }
  const rows = (state.probes || []).slice().reverse();
  const [filter, show] = useState<keyof typeof labels>("all");
  const quality = (id?: string | null) =>
    id ? state.quality?.[id] : undefined;
  const views = rows.map((r) => quality(r.artefact)).filter((v) => v != null);
  const filtered = (v: ReturnType<typeof quality>) =>
    v?.sources.filter((s) => s.kind !== "candidate").length || 0;
  const groups = {
    all: rows,
    flagged: rows.filter((r) => filtered(quality(r.artefact)) > 0),
    review: rows.filter((r) => r.quarantine && !r.resolution),
    retest: rows.filter((r) => r.resolution?.decision === "retest"),
  };
  const labels = {
    all: "All probes",
    flagged: "Flagged links",
    review: "Needs review",
    retest: "Marked for retest",
  };
  return (
    <section className="probes">
      <div className="probe-heading">
        <div>
          <h2>Research probes</h2>
          <p>
            Compare the same question across surfaces. Each run needs approval.
          </p>
        </div>
        {start && (
          <button className="accent" onClick={() => start({})}>
            <Search />
            New probe
          </button>
        )}
      </div>
      {error && <p role="alert">{error}</p>}
      {views.length > 0 && (
        <p className="quality-counts">
          Answers cleaned · {views.filter((v) => v.clean != null).length} &nbsp;
          / &nbsp; Links set aside ·{" "}
          {views.reduce((sum, v) => sum + filtered(v), 0)}
        </p>
      )}
      {!!rows.length && (
        <div className="quality-tabs">
          {(["all", "flagged", "review", "retest"] as const).map((k) => (
            <button key={k} aria-pressed={filter === k} onClick={() => show(k)}>
              {labels[k]} · {groups[k].length}
            </button>
          ))}
        </div>
      )}
      {rows.length > 0 && !groups[filter].length && (
        <p>No probes in this queue.</p>
      )}
      {groups[filter].map((row) => {
        const { plan, usage } = row,
          item = row.artefact && items.get(row.artefact);
        return (
          <article key={row.id}>
            <div className="kicker">
              {plan.surface} · {plan.market} · Run {plan.repetition}
            </div>
            <h3>{plan.question}</h3>
            <p>
              {plan.target} ·{" "}
              {item
                ? item.data.mention
                  ? "Mentioned"
                  : "No mention in captured text"
                : row.quarantine
                  ? row.resolution
                    ? row.resolution.decision === "retest"
                      ? "Marked for retest"
                      : "Excluded after review"
                    : "Needs review"
                  : status[row.status]}
              {plan.target_in_prompt ? " · Named in question" : ""}
            </p>
            {filtered(quality(row.artefact)) > 0 && (
              <p>Links set aside · {filtered(quality(row.artefact))}</p>
            )}
            {row.reason && <p>{row.reason}</p>}
            {row.quarantine && <HeldAnswer row={row} change={change} />}
            <details>
              <summary>Probe receipt</summary>
              <p>
                {plan.model && plan.model + " · "}
                {plan.conditions}
              </p>
              <p>
                {row.approved} · {row.actor} ·{" "}
                {plan.funding === "personal" ? "Personal workspace" : "Own key"}
              </p>
              <p>{plan.cost}</p>
              {usage && (
                <p>
                  {usage.account_checks ? "1 free account check · " : ""}
                  {usage.requests}{" "}
                  {plan.provider === "serpapi"
                    ? "search requests"
                    : "provider requests"}{" "}
                  · {row.elapsed_ms} ms
                  {usage.web_search_calls != null &&
                    " · Search events " + usage.web_search_calls}
                  {usage.completed_search_events != null &&
                    " · Completed " + usage.completed_search_events}
                  {usage.input_tokens != null &&
                    " · Input tokens " + usage.input_tokens}
                  {usage.output_tokens != null &&
                    " · Output tokens " + usage.output_tokens}
                </p>
              )}
              <p>Receipt {row.id}</p>
              {usage?.provider_ids?.map((id, i) => (
                <p key={i}>Provider run {id}</p>
              ))}
            </details>
            <div className="probe-actions">
              {item && (
                <button onClick={() => openItem(item)}>
                  Open answer <ArrowRight />
                </button>
              )}
              {start &&
                (row.status === "pending" ? (
                  <>
                    <p>
                      Reload before closing an interrupted run. Check provider
                      usage, as a charge may have occurred.
                    </p>
                    <button onClick={() => close(row.id)}>
                      Close as unknown
                    </button>
                  </>
                ) : (
                  <button onClick={() => start(plan)}>Reuse question</button>
                ))}
            </div>
          </article>
        );
      })}
    </section>
  );
}
