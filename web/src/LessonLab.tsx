import { ResultsTable } from "./shared/ResultsTable";
import { present, entries } from "./features/lab/schema";
type Study = Recording["study"];
import type { Recording } from "./features/lab/lessons";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";

const routes: Record<string, string> = {
  skip: "No new memory",
  case: "Case record",
  merchant: "Merchant knowledge",
  pattern: "Proposed pattern",
  harness: "System review",
};
const nameOf = (value: Study["triage"][number]["before"]) =>
  routes[value?.choice?.route] || "Read failed";
const arms = {
  minimal: "Basic instructions",
  lesson: "Basic + lesson",
  skill: "Investigation skill",
  both: "Skill + lesson",
};
const eventNames: Record<string, string> = {
  a: "Wrong variant",
  b: "Return policy",
  c: "Address change",
  d: "Typography",
  e: "Access incident",
  f: "Second merchant",
  g: "Copied link",
  h: "Repeated policy",
};

function Review({ events }: { events: Study["triage"] }) {
  const [selected, pick] = useState("a"),
    event = present(events.find((item) => item.id === selected));
  return (
    <>
      <h2>Which observations deserve a memory?</h2>
      <p>
        Tess sorted eight fictional observations twice. Between readings, two
        corrections challenged an apparent pattern and a merchant policy. She
        matched the reference in {events.filter((e) => e.before.match).length}{" "}
        cases before the corrections and{" "}
        {events.filter((e) => e.after.match).length} after.
      </p>
      <div className="evGrid">
        <div className="evChoices">
          {events.map((e) => (
            <button
              key={e.id}
              aria-pressed={selected === e.id}
              onClick={() => pick(e.id)}
            >
              <strong>{eventNames[e.id]}</strong>
              <small>
                {nameOf(e.before)}
                {nameOf(e.before) !== nameOf(e.after) &&
                  " → " + nameOf(e.after)}
                {(!e.before.match || !e.after.match) && " · Check"}
              </small>
            </button>
          ))}
        </div>
        <div className="evDetail" key={selected}>
          <div className="evMeta">Observation {event.id}</div>
          <h2>{eventNames[selected]}</h2>
          <p>{event.event}</p>
          <div className="evSteps">
            {(["before", "after"] as const).map((stage, i) => {
              const result = event[stage];
              return (
                <div key={stage}>
                  {i === 1 && (
                    <details open={!!event.update || event.id === "a"}>
                      <summary>What changed</summary>
                      {events
                        .filter((e) => e.update)
                        .map((e) => (
                          <p key={e.id}>{e.update}</p>
                        ))}
                    </details>
                  )}
                  <div className="evMeta">
                    {i ? "After corrections" : "First read"} ·{" "}
                    {result.match ? "Matches reference" : "Review difference"}
                  </div>
                  <b>{nameOf(result)}</b>
                  <p>{result.choice?.reason}</p>
                  {!result.match && (
                    <p>Reference · {routes[result.expected]}</p>
                  )}
                  {result.choice && (
                    <details>
                      <summary>What would change Tess’s mind?</summary>
                      <p>{result.choice.challenge}</p>
                    </details>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </>
  );
}
function Cases({ cases }: Pick<Study, "cases">) {
  const [index, pick] = useState(() =>
      cases.findIndex((c) => c.id === "revision"),
    ),
    row = present(cases[index]);
  return (
    <div className="evGrid">
      <div className="evChoices">
        {cases.map((r, i) => (
          <button key={r.id} aria-pressed={i === index} onClick={() => pick(i)}>
            <strong>{r.claim}</strong>
            <small>
              {Object.values(r.runs).filter((s) => s.path).length}/4 complete
              paths match
            </small>
          </button>
        ))}
      </div>
      <div className="evDetail" key={index}>
        <div className="evMeta">
          Reference · {row.answer} · Stop at R{row.stop}
        </div>
        <h2>{row.claim}</h2>
        <p>{row.why}</p>
        {row.id === "copies" && (
          <div className="evNext">
            <b>Reference needs review</b>
            <p>
              All four readings identified a conflict on the listing and called
              the lot unknown. Those can both be true. The original reference
              and scores remain unchanged.
            </p>
          </div>
        )}
        {row.id === "revision" && (
          <div className="evNext">
            <b>Missed correction</b>
            <p>
              With the lesson alone, Tess stopped at the first conflict. All
              three other readings reached the mill’s correction for K8.
            </p>
          </div>
        )}
        <details>
          <summary>Inspect the queue in reveal order</summary>
          {row.records.map((v, i) => (
            <p key={i}>
              R{i} · {v}
            </p>
          ))}
        </details>
        {entries(arms).map(([key, label]) => {
          const run = row.runs[key];
          return (
            <details key={key}>
              <summary>
                {label} · {run.answer} · {run.calls} reads
              </summary>
              <p>
                {run.path
                  ? "Full path matched"
                  : !run.correct
                    ? "Decision differs"
                    : !run.records_cited
                      ? "Missing required citation"
                      : "Different stopping point"}
              </p>
              {run.steps.map((step, i) => (
                <div key={i}>
                  <p>
                    <b>
                      R{i} · {step?.action || "Failed"}
                    </b>{" "}
                    {step?.reason}
                  </p>
                  {step?.citations.map((c) => (
                    <p key={c.source}>
                      {c.source} · “{c.quote}”
                    </p>
                  ))}
                </div>
              ))}
            </details>
          );
        })}
      </div>
    </div>
  );
}

export default function LessonLab({ study, setStudy }: Recording & Controls) {
  const { triage, totals, comparisons, usage } = study;
  return (
    <section className="sourceReplay">
      <h1>What should Tess remember?</h1>
      <p>
        Two separate tests of learning. Can Tess recognise an observation worth
        keeping? Does a previous lesson improve her next investigation?
      </p>
      <Review events={triage} />
      <h2>Did the source authority lesson help?</h2>
      <p>
        No improvement on this panel. The lesson alone preceded one early stop.
        All four readings also exposed a problem with the Vela reference.
      </p>
      <details>
        <summary>Read the candidate lesson</summary>
        <p>{study.lesson}</p>
      </details>
      <p>
        The same eight fictional claims were tested four ways. A full path needs
        the right answer, stopping point and a quote from each required record.
      </p>
      <ResultsTable
        className="hybridResults"
        label="Source authority lesson results"
      >
        <thead>
          <tr>
            {[
              "Instructions",
              "Answers",
              "Full paths",
              "Early stops",
              "Calls",
              "Tokens",
              "p95",
            ].map((t) => (
              <th key={t}>{t}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {entries(arms).map(([key, label]) => {
            const s = totals[key];
            return (
              <tr key={key}>
                <th scope="row">{label}</th>
                <td>{s.correct}/8</td>
                <td>{s.path}/8</td>
                <td>{s.early}</td>
                <td>{s.calls}</td>
                <td>{s.tokens.toLocaleString("en-GB")}</td>
                <td>{(s.p95_ms / 1000).toFixed(1)} s</td>
              </tr>
            );
          })}
        </tbody>
      </ResultsTable>
      <div className="evNext">
        <b>Adding the lesson · No release</b>
        {comparisons.slice(0, 2).map((c) => (
          <p key={c.base}>
            {entries(arms).find(([name]) => name === c.base)?.[1]} ·{" "}
            {c.corrected.length} paths improved · {c.regressed.length} regressed
            {c.new_failure ? " · New failure" : ""}
          </p>
        ))}
      </div>
      <Cases cases={study.cases} />
      <details>
        <summary>Method and limits</summary>
        <p>
          Terra · {usage.calls} calls including two observation reviews ·{" "}
          {usage.failed} failed · {usage.tokens.toLocaleString("en-GB")} tokens.
          The 95th percentile is the slowest of eight journeys in each
          condition.
        </p>
        <p>
          Each investigation saw one record at a time, with up to two simulated
          lookups. A quote check establishes the source of the words. It cannot
          prove that those words support a conclusion. The references were
          written for this study and hidden during the run. There was one
          reading per condition. All results are inactive.
        </p>
      </details>
      <div className="evActions">
        <button onClick={() => setStudy("patterns")}>
          Review the original lesson
        </button>
      </div>
    </section>
  );
}
