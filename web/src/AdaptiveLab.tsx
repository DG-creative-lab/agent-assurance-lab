import { present } from "./features/lab/schema";
type Study = Recording["study"];
type Task = Study["panel"]["cases"][number];
type Split = Study["splits"][string];
import type { Recording } from "./features/lab/adaptive";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";

const verdict: Record<string, string> = {
  supports: "Supported",
  contradicts: "Contradicted",
  insufficient: "Evidence missing",
  ask: "Ask the shopper",
  failed: "Read failed",
};
const routes: Record<string, string> = {
  stop: "Stop now",
  adaptive: "Let Tess choose",
  always: "Always open",
  uncertain: "Open if unresolved",
};
const total = (n: number, d: number) => n + " / " + d;
const measures: Array<
  [string, (s: Split["scores"][string]) => string | number]
> = [
  ["Action and verdict", (s) => total(s.matched, s.eligible)],
  ["Verdict against all notes", (s) => total(s.answers, s.judged)],
  [
    "Verdict against visible notes",
    (s) => total(s.stage_correct, s.stage_judged),
  ],
  ["Wrong firm answers", (s) => s.wrong_decisive],
  ["Correct opens per lookup", (s) => total(s.hits, s.opened)],
  ["Required notes opened", (s) => total(s.hits, s.needed)],
  ["Unneeded lookups", (s) => s.extra],
  ["Questions for shoppers", (s) => s.questions],
  ["Premature / delayed questions", (s) => s.premature + " / " + s.delayed],
  ["Missed questions", (s) => s.missed_question],
  ["Cases changing across runs", (s) => s.flips.join(", ") || "None"],
  ["Model requests", (s) => s.requests],
  ["Tokens", (s) => s.tokens.toLocaleString("en-GB")],
  ["Journey p95", (s) => (s.journey_p95_ms / 1000).toFixed(2) + " s"],
];

function Comparison({ summary }: { summary: Split }) {
  const [control, select] = useState("stop");
  const { scores } = summary;
  return (
    <details>
      <summary>Compare stopping policies and workload</summary>
      <label>
        Compare Tess with
        <select value={control} onChange={(e) => select(e.target.value)}>
          {["stop", "always", "uncertain"].map((k) => (
            <option value={k} key={k}>
              {routes[k]}
            </option>
          ))}
        </select>
      </label>
      <table className="testScores">
        <thead>
          <tr>
            <th scope="col">Measure</th>
            <th scope="col">{routes[control]}</th>
            <th scope="col">Tess</th>
          </tr>
        </thead>
        <tbody>
          {measures.map(([label, get]) => (
            <tr key={label}>
              <th scope="row">{label}</th>
              <td>{get(present(scores[control]))}</td>
              <td>{get(present(scores.adaptive))}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        Each policy reuses recorded answers. The exploratory rule opens the next
        note only after an insufficient finding. Tess makes a separate decision
        from the title. Projected workload excludes the unused answer and any
        network cost to retrieve merchant evidence.
      </p>
    </details>
  );
}

function Endpoint({
  value,
  label,
  active,
}: {
  value: Study["rows"][number]["before"];
  label: string;
  active: boolean;
}) {
  return (
    <div>
      <div className="evMeta">
        {label} · {active ? "Tess’s path" : "Comparison only"}
      </div>
      <h3>{verdict[value?.finding || "failed"]}</h3>
      {value && (
        <>
          <p>{value.reason}</p>
          <small>
            {value.source} note · “{value.quote}”
          </small>
        </>
      )}
    </div>
  );
}

function Journey({ task, study }: { task: Task; study: Study }) {
  const [run, select] = useState(1);
  const row = present(
    study.rows.find((r) => r.id === task.id && r.round === run),
  );
  const { sources } = study.panel;
  const path = row.paths.adaptive;
  const second = present(sources[task.second]);
  return (
    <div className="evDetail">
      <div className="evMeta">
        {task.id} · {present(sources[task.first]).merchant} · {task.market}
      </div>
      <h2>{task.claim}</h2>
      <div className="evActions">
        {[1, 2].map((i) => (
          <button key={i} onClick={() => select(i)} aria-pressed={run === i}>
            Run {i}
          </button>
        ))}
      </div>
      <details>
        <summary>What could Tess see?</summary>
        <p>Initial note · {present(sources[task.start]).text}</p>
        <p>First lookup · {present(sources[task.first]).text}</p>
        <p>Next title · {second.title}</p>
      </details>
      <div aria-live="polite">
        <div className="evNext">
          <div className="evMeta">
            {path.route === null
              ? "Reviewers disagreed"
              : path.route
                ? "Action matched"
                : "Action missed"}{" "}
            ·{" "}
            {path.answer === null
              ? "Verdict disputed"
              : path.answer
                ? "Verdict matched"
                : "Verdict missed"}
          </div>
          <h3>
            {path.action === "open"
              ? "Open " + second.title
              : path.action === "stop"
                ? "Stop after the first lookup"
                : "No valid decision"}
          </h3>
          <p>{row.choice?.reason}</p>
        </div>
        <div className="evSteps">
          <Endpoint
            label="Stop after one"
            value={row.before}
            active={path.action === "stop"}
          />
          <div>
            <b>
              {path.action === "open"
                ? "Second lookup"
                : "Only the comparison opened this note"}
            </b>
            <p>{second.text}</p>
            <a href={second.url} target="_blank" rel="noreferrer">
              {second.merchant} · {second.title} ↗
            </a>
          </div>
          <Endpoint
            label="After two"
            value={row.after}
            active={path.action === "open"}
          />
        </div>
      </div>
      {task.id === "K2" && (
        <p>
          Review needed. Both readings identify conflicting measurements.
          Rejecting an unambiguous threshold and withholding a fit
          recommendation answer different questions. The original labels remain
          unchanged.
        </p>
      )}
      <details>
        <summary>Independent decisions and source links</summary>
        {Object.entries(study.reviews).map(([key, review]) => {
          const { before, after } = present(review[task.id]);
          return (
            <div key={key}>
              <p>
                <b>
                  Reviewer {key.toUpperCase()} · {before.action} ·{" "}
                  {verdict[before.finding]}
                </b>
              </p>
              <p>{before.why}</p>
              <p>
                With all notes · {verdict[after.finding]} · {after.why}
              </p>
            </div>
          );
        })}
        <div className="evSteps">
          {[task.start, task.first, task.second].map((id) => (
            <div key={id}>
              <a
                href={present(sources[id]).url}
                target="_blank"
                rel="noreferrer"
              >
                {present(sources[id]).title} ↗
              </a>{" "}
              · {present(sources[id]).date}
            </div>
          ))}
        </div>
      </details>
    </div>
  );
}

export default function AdaptiveLab({ study, setStudy }: Recording & Controls) {
  const [split, setSplit] = useState("replay");
  const [id, pick] = useState<string | null>("C1");
  const summary = present(study.splits[split]);
  const adaptive = present(summary.scores.adaptive),
    stop = present(summary.scores.stop);
  const tasks = study.panel.cases.filter((c) => c.split === split);
  const task = present(tasks.find((c) => c.id === id) || tasks[0]);
  return (
    <section className="patternStudy">
      <h1>When should Tess open another source?</h1>
      <p>
        Tess has read one merchant note beyond the initial evidence. She can
        open one more note from its title, answer now, ask the shopper or leave
        a gap unresolved.
      </p>
      <div className="evActions">
        {Object.entries({
          replay: "Earlier failures",
          fresh: "Fresh merchants",
        }).map(([key, label]) => (
          <button
            key={key}
            aria-pressed={split === key}
            onClick={() => {
              setSplit(key);
              pick(null);
            }}
          >
            {label}
          </button>
        ))}
      </div>
      <div className="evNext">
        <div className="evMeta">
          {tasks.length} claims · Two passes · Offline replay
        </div>
        <h3>
          {total(adaptive.answers, adaptive.judged)} correct verdicts with Tess
          choosing · {total(stop.answers, stop.judged)} stopping after one
        </h3>
        <p>
          {adaptive.matched} of {adaptive.eligible} attempts matched both the
          reviewers’ choice and final verdict. Tess opened {adaptive.opened}{" "}
          extra notes, including {adaptive.extra} the reviewers would skip.
        </p>
      </div>
      <p>
        {split === "replay"
          ? "On both passes Tess checked the Google footnote for voice calls and stopped at the promotion terms for data speed. The first source was held fixed."
          : "Tess chose the reference action on every pass. One Cricut verdict differed. Always opening used fewer model calls here because all notes were already saved."}
      </p>
      <button className="evBack" onClick={() => setStudy("cost")}>
        Compare combined calls and acquisition costs →
      </button>
      <Comparison summary={summary} />
      <div className="evGrid">
        <div className="evChoices">
          {tasks.map((t) => (
            <button
              key={t.id}
              aria-pressed={t.id === task.id}
              onClick={() => pick(t.id)}
            >
              <strong>
                {t.id} · {present(study.panel.sources[t.start]).merchant}
              </strong>
              <small>{t.claim}</small>
            </button>
          ))}
        </div>
        <Journey key={task.id} task={task} study={study} />
      </div>
      <p>
        Each run measured both outcomes independently. Tess chose before the
        second passage was revealed. Two AI reviewers judged the same summaries
        in stages. These authored cases do not measure real shopper outcomes.
      </p>
      <button className="evBack" onClick={() => setStudy("failures")}>
        Revisit the original source choices
      </button>
    </section>
  );
}
