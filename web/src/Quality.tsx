import { useWorkspaceAccess } from "./shared/access";
import type { ReviewProps } from "./features/evidence/contracts";
import type { ProbeProps, ProbeRow } from "./features/sources/contracts";
import React, { useState } from "react";
import { ArrowUpRight } from "lucide-react";
import "./quality.css";
import { Investigate, Investigations } from "./Investigation";
import { Reader, Readings } from "./Reader";

const verdicts = {
  supports: "Supports this claim",
  contradicts: "Contradicts this claim",
  insufficient: "Insufficient evidence",
};

function Excerpt({
  label,
  text,
  value,
  edit,
  limit,
}: {
  label: string;
  text: string;
  value: string;
  edit: (v: string) => void;
  limit: number;
}) {
  return (
    <div>
      <label>{label}</label>
      <textarea
        aria-label={label + " text"}
        readOnly
        rows={5}
        value={text}
        onSelect={(e) => {
          const {
            value,
            selectionStart: start,
            selectionEnd: end,
          } = e.currentTarget;
          if (end > start) edit(value.slice(start, end).trim());
        }}
      />
      <textarea
        aria-label={label + " excerpt"}
        rows={2}
        required
        maxLength={limit}
        placeholder="Select text above or paste the exact words here"
        value={value}
        onChange={(e) => edit(e.target.value)}
      />
    </div>
  );
}

export function ReviewClaim({
  report,
  files,
  change,
  api,
  revision,
}: ReviewProps) {
  const access = useWorkspaceAccess();
  const reviewPanel = React.useRef<HTMLDetailsElement>(null);
  const [source, pick] = useState(""),
    [claim, select] = useState(""),
    [quote, extract] = useState("");
  const [file, useFile] = useState(""),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  const [outcome, setOutcome] = useState("");
  const { capture, quality, reviews } = report;
  if (!quality) return null;
  const candidates = capture.citations
    .map((url, i) => ({ url, ...quality.sources[i] }))
    .filter((s) => s.kind === "candidate");
  const current = candidates.find((s) => s.url === source) || candidates[0];
  const matches = files.filter((f) => current?.files?.includes(f.id));
  const doc = matches.find((f) => f.id === file) || matches[0];
  const today = new Date().toISOString().slice(0, 10);
  const omitted = quality.sources.length - candidates.length;

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || !current) return;
    wait(true);
    fail("");
    const form = new FormData(event.currentTarget);
    try {
      if (form.has("product")) {
        const header = [
          "Record: web",
          "Source: " + current.url,
          "Market: " + capture.market,
          "Product: " + form.get("product"),
          "Captured: " + form.get("date"),
          "Review_by: " + form.get("expires"),
        ];
        const text = header.join("\n") + "\n\n" + form.get("passage");
        if (
          !String(form.get("passage") ?? "").trim() ||
          !String(form.get("product") ?? "").trim()
        )
          throw new Error("Add a product and the relevant page text.");
        const saved = await change("upload", {
          name:
            "Page " +
            form.get("date") +
            " " +
            new URL(current.url).hostname.slice(0, 80) +
            ".txt",
          text,
        });
        useFile(saved.state.files.at(-1)?.id ?? "");
        extract("");
        if (event.target instanceof HTMLFormElement)
          event.target.closest("details")?.removeAttribute("open");
      } else {
        if (!doc || access) return;
        await change("cite-probe", {
          id: report.key,
          review: {
            claim,
            quote,
            verdict: outcome,
            citation: current.url,
            file: doc.id,
          },
        });
        select("");
        extract("");
        setOutcome("");
      }
    } catch (e) {
      fail(e instanceof Error ? e.message : "Unavailable");
    } finally {
      wait(false);
    }
  }
  return (
    <div className="quality">
      <h3>Evidence quality</h3>
      <p>
        {candidates.length} candidate{" "}
        {candidates.length === 1 ? "reference" : "references"} ·{" "}
        {reviews.length} analyst {reviews.length === 1 ? "review" : "reviews"}
        {omitted > 0 && " · Links set aside " + omitted}
      </p>
      <Investigations report={report} change={change} />
      <Readings report={report} change={change} />
      {reviews.map((r, i) => (
        <div className="judgment" key={i}>
          <strong>
            {verdicts[r.verdict]}
            {!quality.sources.some((s) => s.files.includes(r.file)) &&
              " · Historical source"}
          </strong>
          <p>“{r.claim}”</p>
          <blockquote>{r.quote}</blockquote>
          <small>
            {r.product} ·{" "}
            {r.verbatim ? "Exact phrase" : "Analyst interpretation"} · {r.actor}{" "}
            · {r.recorded.slice(0, 10)}
          </small>
          {access?.validate !== false &&
            !report.corrected &&
            quality.sources.some((s) => s.files.includes(r.file)) && (
              <button
                type="button"
                onClick={() => {
                  pick(r.citation);
                  select(r.claim);
                  useFile(r.file);
                  extract("");
                  setOutcome("");
                  if (reviewPanel.current) reviewPanel.current.open = true;
                  requestAnimationFrame(() =>
                    reviewPanel.current
                      ?.querySelector(".reader")
                      ?.scrollIntoView({ block: "center" }),
                  );
                }}
              >
                Check independently
              </button>
            )}
          <a href={r.source} target="_blank" rel="noreferrer">
            Source · {new URL(r.source).hostname} <ArrowUpRight />
          </a>
        </div>
      ))}
      {access?.validate !== false && !report.corrected && (
        <details ref={reviewPanel}>
          <summary>Review a claim</summary>
          <p>
            {access
              ? "Select a claim to check against saved evidence."
              : "Tess checks both excerpts against saved text. You judge whether the source supports the claim for this product and market."}
          </p>
          <Excerpt
            label="Answer"
            value={claim}
            edit={select}
            limit={1000}
            text={quality.clean ?? capture.answer}
          />
          <Investigate
            key={report.key + revision}
            api={api}
            report={report}
            change={change}
            revision={revision}
            claim={claim}
            suggested={
              doc?.text.match(/^Product:[ \t]*(.+)$/im)?.[1]?.trim() || ""
            }
          />
          {!current ? (
            <p>
              No cited page to review. You can still search saved product
              evidence.
            </p>
          ) : (
            <>
              <label>
                Reference
                <select
                  value={current.url}
                  onChange={(e) => {
                    pick(e.target.value);
                    useFile("");
                    extract("");
                    setOutcome("");
                    fail("");
                  }}
                >
                  {candidates.map(({ url }, i) => (
                    <option key={url} value={url}>
                      {i + 1}. {url.replace("https://", "")}
                    </option>
                  ))}
                </select>
              </label>
              <a href={current.url} target="_blank" rel="noreferrer">
                Inspect original page <ArrowUpRight />
              </a>
              {access?.upload !== false && (
                <details className="capture-page" key={current.url} open={!doc}>
                  <summary>
                    {doc ? "Add another page capture" : "Add source text"}
                  </summary>
                  <form onSubmit={save}>
                    <p>
                      Save an authorised excerpt from this URL as a searchable
                      project file. Check the product and variant. Tess does not
                      fetch the page.
                    </p>
                    <small>
                      {current.url} · {capture.market}
                    </small>
                    <label>
                      Product or variant
                      <input required maxLength={180} name="product" />
                    </label>
                    <label>
                      Page captured
                      <input
                        required
                        type="date"
                        name="date"
                        max={today}
                        defaultValue={today}
                      />
                    </label>
                    <label>
                      Review by
                      <input required type="date" name="expires" min={today} />
                    </label>
                    <label>
                      Page text
                      <textarea
                        name="passage"
                        rows={4}
                        maxLength={20000}
                        required
                      />
                    </label>
                    <button disabled={busy}>Save to knowledge files</button>
                  </form>
                </details>
              )}
              {doc && (
                <form onSubmit={save}>
                  <label>
                    Current source file
                    <select
                      value={doc.id}
                      onChange={(e) => {
                        useFile(e.target.value);
                        extract("");
                        setOutcome("");
                      }}
                    >
                      {matches.map((f, i) => (
                        <option key={f.id} value={f.id}>
                          {i + 1}. {f.name}
                        </option>
                      ))}
                    </select>
                  </label>
                  <small>{doc.text.split(/\r?\n\r?\n/)[0]}</small>
                  <Reader
                    key={doc.id + current.url + revision}
                    report={report}
                    selection={{ claim, citation: current.url, file: doc.id }}
                    api={api}
                    change={change}
                    revision={revision}
                  />
                  {!access && (
                    <>
                      <Excerpt
                        label="Source"
                        value={quote}
                        edit={extract}
                        limit={1500}
                        text={doc.text
                          .replaceAll("\r\n", "\n")
                          .split("\n\n")
                          .slice(1)
                          .join("\n\n")}
                      />
                      <label>
                        Your assessment
                        <select
                          required
                          value={outcome}
                          onChange={(e) => setOutcome(e.target.value)}
                        >
                          <option value="">Choose an outcome</option>
                          {Object.entries(verdicts).map(([k, v]) => (
                            <option key={k} value={k}>
                              {v}
                            </option>
                          ))}
                        </select>
                      </label>
                      <button
                        disabled={
                          busy || !claim.trim() || !quote.trim() || !outcome
                        }
                      >
                        Save claim review
                      </button>
                    </>
                  )}
                </form>
              )}
            </>
          )}
          {error && <p role="alert">{error}</p>}
        </details>
      )}
    </div>
  );
}

export function HeldAnswer({
  row,
  change,
}: {
  row: ProbeRow;
  change: ProbeProps["change"];
}) {
  const hosted = !!useWorkspaceAccess();
  const [busy, wait] = useState(false),
    [error, fail] = useState("");
  async function resolve(review: "exclude" | "retest") {
    wait(true);
    fail("");
    try {
      await change("resolve-probe", { id: row.id, review });
    } catch (e) {
      fail(e instanceof Error ? e.message : "Unavailable");
    } finally {
      wait(false);
    }
  }
  if (!row.quarantine) return null;
  const { capture } = row.quarantine;
  return (
    <details className="quality">
      <summary>Inspect held answer</summary>
      <p>
        Excluded from scoring and memory. Review does not repeat this request or
        create a brief.
      </p>
      <blockquote>{capture.answer}</blockquote>
      {capture.citations.map((url) => (
        <a key={url} href={url} rel="noreferrer" target="_blank">
          {url}
        </a>
      ))}
      {row.resolution ? (
        <p>
          {row.resolution.decision === "exclude"
            ? "Kept excluded"
            : "Marked for retest"}{" "}
          · {row.resolution.actor} · {row.resolution.recorded.slice(0, 10)}
        </p>
      ) : (
        !hosted && (
          <div className="probe-actions">
            <button disabled={busy} onClick={() => resolve("exclude")}>
              Keep excluded
            </button>
            <button disabled={busy} onClick={() => resolve("retest")}>
              Mark for retest
            </button>
          </div>
        )
      )}
      {error && <p role="alert">{error}</p>}
    </details>
  );
}
