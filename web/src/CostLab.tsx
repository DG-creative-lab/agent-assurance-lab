import { present } from "./features/lab/schema";
type Study = Recording["study"];
type Task = Study["panel"]["cases"][number];
type Sources = Study["panel"]["sources"];
type Scenario = Study["scenarios"][string][string];
import type { Recording } from "./features/lab/cost";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";

const methods: Record<string, string> = {
  separate: "Separate calls",
  combined: "Combined",
  priced: "Combined with price and delay",
  uncertain: "Open if inconclusive",
  always: "Always open",
  stop: "Always stop",
};
const conditions: Record<string, string> = {
  web: "Web estimate",
  saved: "Saved note",
  timeout: "Timeout",
  missing: "Missing source",
  budget: "Over budget",
};
const status: Record<string, string> = {
  stopped: "Stopped",
  opened: "Opened the note",
  timeout: "Timed out",
  missing: "Source unavailable",
  budget: "Budget blocked the lookup",
  invalid: "Invalid reading",
};
const outcome: Record<string, string> = {
  insufficient: "Unresolved",
  ask: "Ask the shopper",
  contradicts: "Contradicted",
  supports: "Supported",
  failed: "Read failed",
};
const usd = (n: number) => "$" + (n / 1e6).toFixed(4);
const seconds = (n: number) => (n / 1000).toFixed(2) + " s";
const fraction = (n: number, d: number) => (d ? n + " / " + d : "—");
const metrics: Array<
  [string, (s: Scenario["scores"][string]) => string | number]
> = [
  ["Action and verdict", (s) => fraction(s.matched, s.eligible)],
  ["Verdict on visible evidence", (s) => fraction(s.visible_answers, s.trials)],
  [
    "Verdict with all notes as reference",
    (s) => fraction(s.full_answers, s.trials),
  ],
  ["Useful attempts", (s) => fraction(s.hits, s.opened)],
  ["Needed lookups attempted", (s) => fraction(s.hits, s.needed)],
  ["Timeouts", (s) => s.timeouts],
  ["Unresolved", (s) => s.uncertain],
  ["Disputed firm answers", (s) => s.unsupported],
  [
    "Missed / delayed shopper questions",
    (s) => s.missed_question + " / " + s.delayed_question,
  ],
  ["Changed across runs", (s) => s.flips.join(", ") || "None"],
  ["Model calls", (s) => s.requests],
  ["Model tokens", (s) => s.tokens.toLocaleString("en-GB")],
  ["Model cost", (s) => usd(s.model_cost)],
  ["Acquisition cost", (s) => usd(s.lookup_cost)],
  ["Total estimate", (s) => usd(s.total_cost)],
  ["Journey p95", (s) => seconds(s.p95_ms)],
];
function Options({
  values,
  active,
  choose,
}: {
  values: Record<string, string>;
  active: string;
  choose: (s: string) => void;
}) {
  return (
    <div className="evActions">
      {Object.entries(values).map(([k, label]) => (
        <button key={k} aria-pressed={active === k} onClick={() => choose(k)}>
          {label}
        </button>
      ))}
    </div>
  );
}

function Detail({
  row,
  task,
  sources,
}: {
  row: Scenario["rows"][number];
  task: Task;
  sources: Sources;
}) {
  const note = present(sources[task.second]);
  return (
    <div className="evSteps">
      <div>
        <div className="evMeta">
          {methods[row.method]} · {status[row.status]}
        </div>
        {row.initial_answer && (
          <p>
            First assessment · {outcome[row.initial_answer.finding]}.{" "}
            {row.initial_answer.reason}
          </p>
        )}
        {row.choice && (
          <p>
            Offered title · {note.title}
            <br />
            {row.choice.reason}
          </p>
        )}
        {row.status === "opened" && (
          <p>
            <a href={note.url} target="_blank" rel="noreferrer">
              {note.title} ↗
            </a>{" "}
            · {note.date}
            <br />
            {note.text}
          </p>
        )}
        <h3>{outcome[row.finding]}</h3>
        {row.answer && (
          <p>
            {row.answer.reason}
            {row.answer.quote && (
              <>
                <br />
                <small>
                  {row.answer.source} note · “{row.answer.quote}”
                </small>
              </>
            )}
          </p>
        )}
        <small>
          {row.passed ? "Matched" : "Differs from reference"} · Expected{" "}
          {row.wanted} / {outcome[row.expected]}
          <br />
          {row.requests} model {row.requests === 1 ? "call" : "calls"} ·{" "}
          {usd(row.model_cost + row.lookup_cost)} · {seconds(row.ms)}
        </small>
      </div>
    </div>
  );
}
export default function CostLab({ study, setStudy }: Recording & Controls) {
  const [split, setSplit] = useState("fresh"),
    [condition, setCondition] = useState("web"),
    [id, pick] = useState<string | null>(null),
    [run, setRun] = useState("1"),
    [method, choose] = useState("combined"),
    [control, compare] = useState("separate");
  const { panel, scenarios, quote, inputs, projection, assessment } = study;
  const { measured } = inputs;
  const { rates, rate_source } = projection.assumptions;
  const { rows, scores } = present(present(scenarios[condition])[split]);
  const tasks = panel.cases.filter((t) => t.split === split);
  const task = present(tasks.find((t) => t.id === id) || tasks[0]);
  const selected = present(scores[method]);
  const pair = [control, method];
  const compareRun = (caseId: string, pass: number) =>
    pair.map((m) =>
      present(
        rows.find((r) => r.id === caseId && r.round === pass && r.method === m),
      ),
    );
  const changes = tasks.flatMap((t) =>
    [1, 2].flatMap((pass) => {
      const [before, after] = compareRun(t.id, pass);
      if (!before || !after) return [];
      if (before.action === after.action && before.finding === after.finding)
        return [];
      return [
        {
          id: t.id,
          pass,
          label:
            before.passed === after.passed
              ? "Changed"
              : after.passed
                ? "Improved"
                : "Regressed",
        },
      ];
    }),
  );
  const notes: Record<string, string> = {
    web:
      "Each optional search adds an estimated " +
      usd(quote.micro_usd) +
      " and " +
      seconds(quote.ms) +
      ", based on three recorded searches.",
    saved:
      "The next note is already saved. Only the model calls have a cost here.",
    timeout:
      "Each attempted lookup times out after " +
      seconds(study.timeout_ms) +
      ". We count the full estimate and withhold firm answers on interrupted paths.",
    missing:
      "The host knows the source is missing. All methods answer from the visible notes without seeing an offer.",
    budget:
      "The lookup exceeds the remaining budget. All methods use only the visible notes.",
  };
  return (
    <section className="patternStudy">
      <h1>Is another lookup worth the cost?</h1>
      <p>
        After one lookup, Tess can give a provisional answer and decide whether
        to continue in a single call. Compare what shoppers hear and what the
        investigation costs.
      </p>
      <Options
        values={{ fresh: "Six merchants", replay: "Earlier failures" }}
        active={split}
        choose={(key) => {
          setSplit(key);
          pick(null);
        }}
      />
      <Options values={conditions} active={condition} choose={setCondition} />
      <p>{notes[condition]}</p>
      <div className="evActions">
        {["Baseline", "Compare with"].map((label, i) => (
          <label key={label}>
            {label}
            <select
              aria-label={label}
              value={pair[i]}
              onChange={(e) => (i ? choose : compare)(e.target.value)}
            >
              {Object.entries(methods).map(([k, name]) => (
                <option key={k} value={k} disabled={pair[1 - i] === k}>
                  {name}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
      <div className="evNext" aria-live="polite">
        <div className="evMeta">
          {methods[method]} · {tasks.length} claims · Two passes
        </div>
        <h3>
          {selected.matched} of {selected.eligible} actions and verdicts matched
          · {usd(selected.total_cost)} projected
        </h3>
        <p>
          {usd(present(scores[control]).total_cost)} →{" "}
          {usd(selected.total_cost)} total · {present(scores[control]).requests}{" "}
          → {selected.requests} model calls · {present(scores[control]).opened}{" "}
          → {selected.opened} lookup attempts ·{" "}
          {seconds(present(scores[control]).p95_ms)} →{" "}
          {seconds(selected.p95_ms)} p95
        </p>
      </div>
      {changes.length > 0 ? (
        <div className="evActions">
          {changes.map((change) => (
            <button
              key={change.id + change.pass}
              aria-pressed={
                task.id === change.id && Number(run) === change.pass
              }
              onClick={() => {
                pick(change.id);
                setRun(String(change.pass));
              }}
            >
              {change.label} · {change.id} · Run {change.pass}
            </button>
          ))}
        </div>
      ) : (
        <p>Both methods chose the same actions and verdicts on every run.</p>
      )}
      <details>
        <summary>Compare answers, workload and costs</summary>
        <table className="testScores">
          <thead>
            <tr>
              <th scope="col">Measure</th>
              {pair.map((m) => (
                <th key={m} scope="col">
                  {methods[m]}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {metrics.map(([label, value]) => (
              <tr key={label}>
                <th scope="row">{label}</th>
                {pair.map((m) => (
                  <td key={m}>{value(present(scores[m]))}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        <p>
          A match requires the agreed action and the full verdict. A blocked or
          timed-out lookup uses the visible verdict instead. Two AI reviewers
          provided the original references. Repeated passes share the same
          cases.
        </p>
      </details>
      <div className="evGrid">
        <div className="evChoices">
          {tasks.map((t) => (
            <button
              key={t.id}
              aria-pressed={task.id === t.id}
              onClick={() => pick(t.id)}
            >
              <strong>
                {t.id} · {present(panel.sources[t.start]).merchant}
              </strong>
              <small>{t.claim}</small>
            </button>
          ))}
        </div>
        <section className="evDetail">
          <h2>{task.claim}</h2>
          <Options
            values={{ 1: "Run 1", 2: "Run 2" }}
            active={run}
            choose={setRun}
          />
          <details>
            <summary>Evidence before the decision</summary>
            {[task.start, task.first].map((k) => (
              <p key={k}>
                {present(panel.sources[k]).title} ·{" "}
                {present(panel.sources[k]).date}
                <br />
                {present(panel.sources[k]).text}
              </p>
            ))}
          </details>
          {compareRun(task.id, Number(run)).map((row) => (
            <Detail
              key={row.method}
              row={row}
              task={task}
              sources={panel.sources}
            />
          ))}
        </section>
      </div>
      <p>
        Offline replay using saved calls and public merchant summaries. No live
        search runs here.
      </p>
      <details>
        <summary>Recorded usage and projection assumptions</summary>
        <p>
          The original run measured {measured.requests} {inputs.model} calls
          with {measured.input_tokens.toLocaleString("en-GB")} input tokens and{" "}
          {measured.output_tokens.toLocaleString("en-GB")} output tokens.
          Per-call p95 was {measured.p95_ms} ms.
        </p>
        <p>
          Journey totals simulate the calls on each path. We add their durations
          in sequence and include the lookup delay once per attempt. A timeout
          reserves the full estimate. Actual charges are unknown.
        </p>
        <p>
          {rate_source}. Estimates use {rates.input} micro-USD per input token,{" "}
          {rates.output} per output token and{" "}
          {rates.search.toLocaleString("en-GB")} per search.
        </p>
        <small>
          Recording {inputs.recording.slice(0, 12)} · {projection.kind}{" "}
          projection {projection.id.slice(0, 12)} · {assessment.evaluator}{" "}
          assessment {assessment.id.slice(0, 12)}
        </small>
      </details>
      <button className="evBack" onClick={() => setStudy("adaptive")}>
        Review the original stopping study
      </button>
    </section>
  );
}
