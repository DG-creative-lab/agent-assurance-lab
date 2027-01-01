import { present, entries } from "./features/lab/schema";
import type { Recording } from "./features/lab/completeness";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";
import "./cycle.css";

const methods = {
  short: "Short note only",
  both: "Both notes",
  prefix: "Skip repeated excerpt",
};
const actions: Record<string, string> = {
  supports: "Supports",
  contradicts: "Contradicts",
  scope: "Find exact scope",
  collect: "Collect evidence",
  review: "Human review",
};
const columns = {
  complete: "All facts seen",
  decisive_with_gaps: "Decisive with gaps",
  review: "Review",
  reads: "Reads",
  tokens: "Tokens",
};

function Trace({
  saved,
  inputs,
  group,
  round,
  mode,
}: {
  saved: Recording["saved"];
  inputs: Map<string, Recording["panel"][number]>;
  group: Recording["study"]["groups"][number];
  round: number;
  mode: keyof typeof methods;
}) {
  const trial = present(group.trials[mode][round - 1]);
  const calls = trial.read_ids.map((id) =>
    present(saved.report.rows.find((c) => c.id === id && c.round === round)),
  );
  return (
    <div className="trace">
      <div className="traceTitle">
        <strong>{methods[mode]}</strong>
        <small>{trial.tokens} tokens</small>
      </div>
      <p>
        {calls
          .map((c) => actions[c.result.assessment.verdict] || "Insufficient")
          .join(" + ")}{" "}
        → <b>{actions[trial.action]}</b>
      </p>
      <small>
        {trial.missing.length
          ? "Missing · " + trial.missing.join(" · ")
          : trial.conflict
            ? "Both descriptions present · Conflict remains"
            : "All required details present"}
      </small>
      {trial.quote_gaps.length > 0 && (
        <p>Check excerpt · {trial.quote_gaps.join(", ")}</p>
      )}
      <details>
        <summary>Inspect recorded reads</summary>
        {calls.map((c) => (
          <div key={c.id}>
            <p>
              {present(inputs.get(c.id)).stage === "short" ? "Short" : "Fuller"}{" "}
              note · {c.result.assessment.reason}
            </p>
            {c.result.assessment.quote ? (
              <blockquote>{c.result.assessment.quote}</blockquote>
            ) : (
              <small>No decisive quote</small>
            )}
          </div>
        ))}
      </details>
    </div>
  );
}

export default function CompletenessLab({
  panel,
  saved,
  study,
  setStudy,
}: Recording & Controls) {
  const inputs = new Map(panel.map((item) => [item.id, item]));

  const [selected, select] = useState(0),
    [round, choose] = useState(1);
  const group = present(study.groups[selected]);
  const brief = present(inputs.get(group.short)),
    full = present(inputs.get(group.extended));
  return (
    <section className="memoryLab">
      <h2>Did Tess see the deciding detail?</h2>
      <p>
        Six merchant claims, four rounds each. The same recorded Terra reads are
        replayed through three ways of selecting evidence. The checklists were
        written after the study. They measure which details Tess saw. Human
        accuracy judgements are pending.
      </p>
      <div className="tableWrap skillScores">
        <table aria-label="Evidence completeness by strategy">
          <thead>
            <tr>
              <th>Evidence</th>
              {Object.values(columns).map((label) => (
                <th key={label}>{label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {entries(methods).map(([mode, name]) => {
              const data = study.summary[mode];
              return (
                <tr key={mode}>
                  <th scope="row">
                    {name}
                    <small>
                      {mode === "prefix"
                        ? "Experiment"
                        : mode === "both"
                          ? "Current policy"
                          : "Limited input"}
                    </small>
                  </th>
                  {entries(columns).map(([key, label]) => (
                    <td key={key} data-label={label}>
                      {data[key].toLocaleString("en-GB")}
                      {key === "complete" ? "/" + data.assigned : ""}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p>
        Each short note deliberately omits a detail. The experimental rule skips
        it only when its entire text starts the fuller note from the same page
        and date. It halved the reads here but bypassed four reviews. It is off
        in projects.
      </p>
      <div className="quality">
        <h3>Trace a decision</h3>
        <label htmlFor="claim-pair">Merchant case</label>
        <select
          id="claim-pair"
          value={selected}
          onChange={(e) => select(Number(e.target.value))}
        >
          {study.groups.map((g, i) => (
            <option key={g.short} value={i}>
              {g.topic}
            </option>
          ))}
        </select>
        <p>
          {brief.input.product} · {brief.input.captured}
        </p>
        <strong>{brief.input.claim}</strong>
        <blockquote>
          {brief.input.passage}
          <b className="addition">
            {full.input.passage.slice(brief.input.passage.length)}
          </b>
        </blockquote>
        <small>
          The fuller note adds the text in bold. Both summaries come from one
          page.
        </small>
        <details>
          <summary>Required details and exact phrases</summary>
          {Object.entries(present(study.requirements[group.topic])).map(
            ([name, text]) => (
              <p key={name}>
                <b>{name}</b> · “{text}”
              </p>
            ),
          )}
          <a href={brief.source} target="_blank" rel="noreferrer">
            Merchant page ↗
          </a>
        </details>
        <div
          className="quality-tabs rounds"
          role="group"
          aria-label="Recorded round"
        >
          {[1, 2, 3, 4].map((n) => (
            <button
              key={n}
              aria-pressed={n === round}
              onClick={() => choose(n)}
            >
              Round {n}
            </button>
          ))}
        </div>
        <div aria-live="polite">
          {entries(methods).map(([mode]) => (
            <Trace
              inputs={inputs}
              saved={saved}
              key={mode}
              mode={mode}
              group={group}
              round={round}
            />
          ))}
        </div>
      </div>
      <h3>Earlier cases with one note</h3>
      <p>
        These four inputs are outside the comparison above. Two lack an explicit
        definition. The other two are controls with an explicit statement.
      </p>
      {study.prior.map((row) => (
        <details key={row.id} className="quality">
          <summary>
            {present(inputs.get(row.id)).topic} ·{" "}
            {row.missing.length ? "Missing detail" : "Detail present"}
          </summary>
          <p>{present(inputs.get(row.id)).input.claim}</p>
          <blockquote>{present(inputs.get(row.id)).input.passage}</blockquote>
          {row.missing.length > 0 && <p>Missing · {row.missing.join(", ")}</p>}
          <small>{row.verdicts.join(" · ")}</small>
        </details>
      ))}
      <div className="quality-tabs">
        <button onClick={() => setStudy("cycle")}>
          Explore the improvement cycle →
        </button>
      </div>
    </section>
  );
}
