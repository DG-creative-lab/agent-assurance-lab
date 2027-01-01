import { present, entries } from "./features/lab/schema";
type Study = Recording["study"];
type Task = Study["panel"]["cases"][number];
type Sources = Study["panel"]["sources"];
type Split = Study["splits"][string];
import { failureRounds, type Recording } from "./features/lab/failures";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";

const arms = { ordinary: "Ordinary", falsify: "Explicit falsification" };
const verdict: Record<string, string> = {
  supports: "Supported",
  contradicts: "Contradicted",
  ask: "Ask the shopper",
  insufficient: "Insufficient evidence",
  failed: "Invalid read",
};
const menu = { fresh: "Fresh merchants", familiar: "Familiar failures" };
const count = (a: number, b: number) => a + " / " + b;
const measures: Array<
  [string, (s: Split["scores"]["ordinary"]) => string | number]
> = [
  ["Right action and answer", (s) => count(s.matched, s.eligible)],
  ["Right answer", (s) => count(s.answers, s.judged)],
  ["Wrong firm answers", (s) => s.wrong_decisive],
  ["Correct source per lookup", (s) => count(s.hits, s.opened)],
  ["Required sources found", (s) => count(s.hits, s.needed)],
  ["Unnecessary lookups", (s) => s.extra],
  ["Unnecessary questions", (s) => s.unnecessary_questions],
  ["Missed questions", (s) => s.missed_questions],
  [
    "Final excerpts with all key phrases",
    (s) => count(s.complete_quotes, s.trials),
  ],
  ["Cases changing across runs", (s) => s.flips.join(", ") || "None"],
  ["Requests", (s) => s.requests],
  ["Failed reads", (s) => s.failed],
  ["Tokens", (s) => s.tokens.toLocaleString("en-GB")],
  ["Call p95", (s) => (s.p95_ms / 1000).toFixed(2) + " s"],
];

function Summary({ scores, changes }: Pick<Split, "scores" | "changes">) {
  const left = scores.ordinary,
    right = scores.falsify;
  return (
    <>
      <div className="evNext">
        <div className="evMeta">
          Source choice and verdict · Two runs per case
        </div>
        <h3>
          {count(left.matched, left.eligible)} ordinary ·{" "}
          {count(right.matched, right.eligible)} with falsification
        </h3>
        <p>
          {changes.corrected.length} improved · {changes.regressed.length}{" "}
          worsened · {changes.merchants.length} merchants with a repeated
          improvement
        </p>
      </div>
      <details>
        <summary>Compare decisions, evidence and cost</summary>
        <table className="testScores">
          <thead>
            <tr>
              <th scope="col">Measure</th>
              {Object.values(arms).map((a) => (
                <th scope="col" key={a}>
                  {a}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {measures.map(([name, value]) => (
              <tr key={name}>
                <th scope="row">{name}</th>
                {entries(arms).map(([a]) => (
                  <td key={a}>{value(scores[a])}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        <p>
          Correct source counts require the reference note. Repeats reverse the
          menu and the order of the two methods. Key phrases are a separate
          diagnostic. Missing one does not by itself make an answer wrong.
        </p>
      </details>
    </>
  );
}

function Attempt({
  row,
  sources,
}: {
  row: Study["rows"][number];
  sources: Sources;
}) {
  const source = sources[row.action];
  return (
    <div>
      <div className="evMeta">{arms[row.arm]}</div>
      <h3>
        {verdict[row.finding]} ·{" "}
        {row.issues.join(" · ") || (row.passed ? "Matched" : "Disputed")}
      </h3>
      <p>
        {source
          ? "Opened " + source.title
          : row.plan
            ? "Stopped without opening a note"
            : "No valid decision"}
      </p>
      {source && <p>{row.plan.reason}</p>}
      {row.decision && <p>{row.decision.reason}</p>}
      {row.plan && (
        <details>
          <summary>Inspect the evidence</summary>
          <p>Initial excerpt · “{row.plan.quote}”</p>
          {source && (
            <>
              <p>{source.text}</p>
              <a href={source.url} target="_blank" rel="noreferrer">
                {source.merchant} · {source.title} ↗
              </a>
              {row.decision && <p>Final excerpt · “{row.decision.quote}”</p>}
            </>
          )}
          {row.decision && (
            <p>
              {row.missing.length
                ? "Phrases missing from the final excerpt · " +
                  row.missing.join(" / ")
                : "All key phrases present"}
            </p>
          )}
        </details>
      )}
    </div>
  );
}

function Group({ study, split }: { study: Study; split: string }) {
  const { panel, rows, reviews, targets } = study;
  const cases = panel.cases.filter((c) => c.split === split);
  const { sources } = panel;
  const attempts = (id: string) => rows.filter((r) => r.id === id);
  const hasIssue = (c: Task) => attempts(c.id).some((r) => r.issues.length);
  const first = cases.find(hasIssue) || cases[0];
  const [task, pick] = useState(present(first));
  const [run, repeat] = useState(1);
  const target = present(targets[task.id]);
  const start = present(sources[task.start]);
  const options = run === 1 ? task.menu : [...task.menu].reverse();
  return (
    <>
      <Summary {...present(study.splits[split])} />
      <h2>Failures to investigate</h2>
      <p>
        Each entry groups one issue across both runs. A persistent issue
        occurred in both runs with both methods.
      </p>
      <div className="evActions">
        {present(study.splits[split]).queue.map(
          ({ id, issue, rounds, persistent }) => {
            const queuedCase = present(cases.find((c) => c.id === id));
            const firstRound = present(rounds.ordinary[0] ?? rounds.falsify[0]);
            return (
              <button
                key={id + issue}
                onClick={() => {
                  pick(queuedCase);
                  repeat(firstRound);
                }}
              >
                {id} · {issue} ·{" "}
                {persistent
                  ? "Persistent"
                  : rounds.ordinary.length + rounds.falsify.length + " of 4"}
              </button>
            );
          },
        )}
      </div>
      <div className="evGrid">
        <div className="evChoices">
          {cases.map((c) => (
            <button
              key={c.id}
              aria-pressed={task.id === c.id}
              onClick={() => pick(c)}
            >
              <strong>
                {c.id} · {present(sources[c.start]).merchant}
              </strong>
              <small>{c.seed}</small>
              <small>
                {[...new Set(attempts(c.id).flatMap((r) => r.issues))].join(
                  " · ",
                ) || "No scored error"}
              </small>
            </button>
          ))}
        </div>
        <div className="evDetail">
          <div className="evMeta">
            {task.id} · {task.market} · {task.seed}
          </div>
          <h2>{task.claim}</h2>
          <p>{start.text}</p>
          <div className="evActions">
            {failureRounds.map((n) => (
              <button
                key={n}
                aria-pressed={run === n}
                onClick={() => repeat(n)}
              >
                Run {n}
              </button>
            ))}
          </div>
          <p>
            Offered notes ·{" "}
            {options.map((k) => present(sources[k]).title).join(" / ")}
          </p>
          <div className="evSteps" aria-live="polite">
            {entries(arms).map(([arm]) => (
              <Attempt
                key={arm + task.id + run}
                row={present(
                  attempts(task.id).find(
                    (r) => r.round === run && r.arm === arm,
                  ),
                )}
                sources={sources}
              />
            ))}
          </div>
          <details key={task.id}>
            <summary>Reference decision and source record</summary>
            <p>
              {target.action === "stop"
                ? "Stop"
                : sources[target.action]?.title || "Disputed route"}{" "}
              · {verdict[target.verdict] || "Disputed finding"}
            </p>
            {Object.entries(reviews).map(([name, r]) => (
              <p key={name}>
                Reviewer {name.toUpperCase()} · {present(r[task.id]).why}{" "}
                {present(r[task.id]).reason}
              </p>
            ))}
            <p>
              Only the initial text and option titles were visible at the start.
              Dates below belong to the archive.
            </p>
            <div className="evSteps">
              {[task.start, ...options].map((k) => (
                <div key={k}>
                  <a
                    href={present(sources[k]).url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    {present(sources[k]).title} ↗
                  </a>
                  <p>
                    {present(sources[k]).date} · {present(sources[k]).text}
                  </p>
                </div>
              ))}
            </div>
          </details>
        </div>
      </div>
    </>
  );
}

export default function FailureLab({ study, setStudy }: Recording & Controls) {
  const [split, choose] = useState("fresh");
  return (
    <section className="patternStudy">
      <h1>Does asking Tess to falsify a hypothesis help?</h1>
      <p>
        Terra investigated the same claims twice per method. We added just one
        sentence to the ordinary instructions.
      </p>
      <p>“{study.instruction}”</p>
      <div className="evActions">
        {Object.entries(menu).map(([key, title]) => (
          <button
            key={key}
            aria-pressed={key === split}
            onClick={() => choose(key)}
          >
            {title}
          </button>
        ))}
      </div>
      <p>
        {split === "fresh"
          ? "Eight new claims across four merchants test whether improvements transfer."
          : "Four questions revisit previous failures in interpreting a listing, a lot, a price change and a sales channel."}
      </p>
      <button className="evBack" onClick={() => setStudy("adaptive")}>
        Test a second lookup
      </button>
      <Group key={split} study={study} split={split} />
      <p>
        Offline replay · {study.usage.requests} recorded requests · No
        activation. Two AI reviewers chose their source from titles before
        receiving the selected note. The questions and summaries were authored
        for this study. Human review remains open.
      </p>
      <button className="evBack" onClick={() => setStudy("falsification")}>
        Compare with the lesson study
      </button>
    </section>
  );
}
