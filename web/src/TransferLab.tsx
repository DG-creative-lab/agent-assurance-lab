import { present, entries } from "./features/lab/schema";
type Item = Recording["study"]["cases"][number];
import type { Recording } from "./features/lab/transfer";
import type { Controls } from "./features/lab/viewer";
import React, { useState } from "react";
import { impactReasons } from "./sourceChange";

const routes = {
  original: "Original hybrid",
  scoped_change: "Simplified hybrid",
  full: "Terra · minimal",
};
const percent = new Intl.NumberFormat("en-GB", {
  style: "percent",
  maximumFractionDigits: 2,
});
const label = (value: string) => (value === "watch" ? "Watch" : "Review");

function Metrics({ scores }: { scores: Recording["study"]["scores"] }) {
  const [round, setRound] = useState(0);
  const { metrics, comparisons } = present(scores[round]);
  const {
    original,
    scoped_change: simple,
    full,
    delegate_changes: removed,
  } = metrics;
  return (
    <>
      <div className="quality-tabs" role="group" aria-label="Repetition">
        {scores.map((_, i) => (
          <button
            key={i}
            aria-pressed={round === i}
            onClick={() => setRound(i)}
          >
            Round {i + 1}
          </button>
        ))}
      </div>
      <p>
        The simplified hybrid caught {simple.hits} of{" "}
        {simple.hits + simple.missed} required reviews and avoided{" "}
        {original.extra - simple.extra} false alerts. It used {simple.requests}{" "}
        of {full.requests} reads, {simple.requests - original.requests} more
        than the original hybrid.
      </p>
      <div
        className="hybridResults"
        tabIndex={0}
        role="region"
        aria-label="Scroll for all comparison measures"
      >
        <table aria-label="Review decisions per round">
          <thead>
            <tr>
              {[
                "Approach",
                "False alerts",
                "Missed",
                "Precision",
                "Recall",
                "Calls",
                "Uncertain",
                "Tokens",
                "Call p95",
              ].map((h) => (
                <th key={h} scope="col">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {entries(routes).map(([route, title]) => {
              const m = metrics[route];
              return (
                <tr key={route}>
                  <th scope="row">{title}</th>
                  <td>{m.extra}</td>
                  <td>{m.missed}</td>
                  <td>{percent.format(m.precision)}</td>
                  <td>{percent.format(m.recall)}</td>
                  <td>{m.requests}</td>
                  <td>{m.uncertain}</td>
                  <td>
                    {(m.input_tokens + m.output_tokens).toLocaleString("en-GB")}
                  </td>
                  <td>{(m.p95_ms / 1000).toFixed(2)} s</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p>
        Hybrid figures count the subset of Terra reads each route would use.
        Call times exclude local processing. Failed reads · {full.failed}
      </p>
      <details>
        <summary>What if we remove the changed-price shortcut?</summary>
        <p>
          In a separate replay after scoring, delegating every apparent change
          to Terra would use {removed.requests} reads, with {removed.missed}{" "}
          missed reviews and {removed.extra} false alerts. This used the same
          recorded answers.
        </p>
      </details>
      <div className="evNext">
        <b>Release on hold</b>
        <p>
          {comparisons.scoped_change.blockers.join(" ")} The simplified hybrid
          asks Terra when a different amount might belong to another offer. An
          uncertain answer keeps the case in Review.
        </p>
      </div>
    </>
  );
}

function CaseDetail({ item }: { item: Item }) {
  return (
    <div className="evDetail">
      <div className="evMeta">
        {item.merchant} · {item.id} · {item.basis}
      </div>
      <h2>{item.input.claim}</h2>
      <p>
        <b>Later note</b>
      </p>
      <p>{item.input.latest}</p>
      <p>
        {item.sources.map(([date, url], i) => (
          <React.Fragment key={url}>
            {i === 1 ? " · " : ""}
            <a href={url} target="_blank" rel="noreferrer">
              {i ? "Later" : "Earlier"} record · {date} ↗
            </a>
          </React.Fragment>
        ))}
      </p>
      <div className="evSteps">
        <div>
          <b>Reference · {label(item.expected)}</b>
          <p>Original rule · {impactReasons[item.rule]}</p>
          <details>
            <summary>Two blind AI reviews</summary>
            {item.reviews.map((r, i) => (
              <div key={i}>
                <p>
                  <b>
                    Reviewer {i ? "B" : "A"} · {label(r.label)}
                  </b>
                </p>
                <p>“{r.quote}”</p>
                <p>{r.reason}</p>
              </div>
            ))}
          </details>
        </div>
        {item.reads.map(({ result, decisions }, i) => (
          <div key={i}>
            <b>
              Round {i + 1} · Terra returned {result.verdict}
            </b>
            {result.quote && <p>“{result.quote}”</p>}
            {entries(routes).map(([key, name]) => (
              <p key={key}>
                {name} · <strong>{label(decisions[key].priority)}</strong> ·{" "}
                {decisions[key].used_model ? "Terra" : "rule"}
              </p>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}

export default function TransferLab({ study, setStudy }: Recording & Controls) {
  const [filter, choose] = useState("Corrections"),
    [id, pick] = useState<string | null>(null);
  const corrected = new Set(
    study.scores.flatMap((s) =>
      s.comparisons.scoped_change.fixed.map((c) => c.id),
    ),
  );
  const groups: Record<string, (c: Item) => boolean> = {
    Corrections: (c) => corrected.has(c.id),
    "Uncertain reads": (c) =>
      c.reads.some((r) => r.result.verdict === "uncertain"),
    "Skipped by both hybrids": (c) =>
      c.reads.every(
        (r) =>
          !r.decisions.original.used_model &&
          !r.decisions.scoped_change.used_model,
      ),
    "All cases": () => true,
  };
  const items = study.cases.filter(present(groups[filter]));
  const active = items.find((c) => c.id === id) || items[0];
  return (
    <section className="sourceReplay">
      <h2>Does the simpler hybrid work on new offers?</h2>
      <Metrics scores={study.scores} />
      <h2>Inspect the decisions</h2>
      <p>
        The review priorities stayed the same in both rounds. For the PS5 disc
        drive, Terra first reported a price change and then expressed
        uncertainty. Both answers kept the case in Review.
      </p>
      <div className="quality-tabs" role="group" aria-label="Cases">
        {Object.keys(groups).map((key) => (
          <button
            key={key}
            aria-pressed={key === filter}
            onClick={() => {
              choose(key);
              pick(null);
            }}
          >
            {key} · {study.cases.filter(present(groups[key])).length}
          </button>
        ))}
      </div>
      <div className="evGrid">
        <div className="evChoices">
          {items.map((c) => (
            <button
              key={c.id}
              aria-pressed={c === active}
              onClick={() => pick(c.id)}
            >
              <strong>{c.input.product}</strong>
              <small>
                {c.kind === "direct" ? "Direct price" : "Context"} ·{" "}
                {study.verdict_flips.includes(c.id)
                  ? "Verdict changed"
                  : label(c.expected)}
              </small>
            </button>
          ))}
        </div>
        {active && <CaseDetail item={active} key={active.id} />}
      </div>
      <details>
        <summary>How the evidence and labels were prepared</summary>
        <p>
          Each of 12 UK offers appears as a simple price and a controlled
          summary with other terms, prices or missing evidence. The notes
          paraphrase dated records. A review is required for a price change or
          missing support. Two AI reviewers independently judged shuffled notes
          before the run. Agreement with both reviewers ·{" "}
          {study.cases.length - study.disputed.length} of {study.cases.length}.
          No human adjudication.
        </p>
        <p>
          {study.binding.model} · {study.started.slice(0, 10)} ·{" "}
          {study.binding.version}
        </p>
        <p>Recording · {study.recording}</p>
      </details>
      <div className="evActions">
        <button onClick={() => setStudy("calibration")}>
          Inspect uncertainty and follow-ups
        </button>
        <button onClick={() => setStudy("substitutions")}>
          Compare models, skills and rules
        </button>
      </div>
    </section>
  );
}
