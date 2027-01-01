import { present, entries } from "./features/lab/schema";
type Study = Recording["study"];
type Task = Study["panel"]["cases"][number];
type Sources = Study["panel"]["sources"];
import type { Recording } from "./features/lab/falsification";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";

const names = { alone: "Short instruction", lesson: "With lesson" };
const verdicts: Record<string, string> = {
  supports: "Supported",
  contradicts: "Contradicted",
  ask: "Ask the shopper",
  insufficient: "Evidence missing",
  failed: "Read failed",
};
function Scorecard({ scores }: Pick<Study, "scores">) {
  const rows: Array<
    [string, (s: Study["scores"]["alone"]) => string | number]
  > = [
    ["Source and answer", (s) => s.matched + " / " + s.eligible],
    ["Answer alone", (s) => s.answers + " / " + s.judged],
    ["Wrong firm answers", (s) => s.wrong_decisive],
    ["Cases that changed between runs", (s) => s.flips.length],
    ["Correct source per lookup", (s) => s.hits + " / " + s.opened],
    ["Required sources found", (s) => s.hits + " / " + s.needed],
    ["Questions for shoppers", (s) => s.questions],
    ["Correct reversals after lookup", (s) => s.refuted],
    ["Requests", (s) => s.requests],
    ["Tokens", (s) => s.tokens.toLocaleString("en-GB")],
    ["Call p95", (s) => (s.p95_ms / 1000).toFixed(2) + " s"],
  ];
  return (
    <details>
      <summary>Compare accuracy, repeatability and cost</summary>
      <table className="testScores">
        <thead>
          <tr>
            <th scope="col">Measure</th>
            {Object.values(names).map((n) => (
              <th scope="col" key={n}>
                {n}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(([name, value]) => (
            <tr key={name}>
              <th scope="row">{name}</th>
              {entries(names).map(([k]) => (
                <td key={k}>{value(scores[k])}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        Each case ran twice with the order of sources reversed. A change means a
        different source, stopping decision or verdict. Exact excerpts are
        checked against summaries. Their meaning still needs human review.
      </p>
    </details>
  );
}

function Note({ note }: { note: Sources[string] }) {
  return (
    <>
      <p>{note.text}</p>
      <a href={note.url} target="_blank" rel="noreferrer">
        {note.merchant} · {note.title} ↗
      </a>
    </>
  );
}

function Journey({
  row,
  sources,
  task,
  idea,
}: {
  row: Study["traces"][number];
  sources: Sources;
  task: Task;
  idea: Study["ideas"][string];
}) {
  const { plan, decision, action, round } = row;
  const options = round === 1 ? task.menu : [...task.menu].reverse();
  return (
    <div className="evSteps">
      {row.arm === "lesson" && (
        <div>
          <b>Candidate from an earlier study</b>
          <p>{idea.lesson}</p>
          <p>{idea.boundary}</p>
          <details>
            <summary>Original test</summary>
            <p>{idea.test}</p>
          </details>
        </div>
      )}
      <div>
        <b>Initial evidence</b>
        <Note note={present(sources[task.start])} />
      </div>
      {plan && (
        <>
          <div>
            <b>Tentative prediction · {verdicts[plan.prediction]}</b>
            <p>What would overturn it?</p>
            <p>{plan.falsifier}</p>
          </div>
          <div>
            <b>
              {action === "stop"
                ? "Stop here"
                : "Open " + present(sources[action]).title}
            </b>
            <p>{plan.reason}</p>
            <small>
              Options ·{" "}
              {options.map((k) => present(sources[k]).title).join(" / ")}
            </small>
            {sources[action] && <Note note={sources[action]} />}
          </div>
        </>
      )}
      <div>
        <b>
          {verdicts[row.finding]} ·{" "}
          {row.outcome === "refuted"
            ? "Prediction reversed"
            : row.outcome === "consistent"
              ? "Prediction held"
              : "Unresolved"}
        </b>
        {decision && (
          <>
            <p>{decision.reason}</p>
            <details>
              <summary>Check the excerpts</summary>
              <p>Initial · “{plan.quote}”</p>
              {sources[action] && <p>Follow-up · “{decision.quote}”</p>}
            </details>
          </>
        )}
      </div>
    </div>
  );
}

export default function FalsificationLab({
  study,
  setStudy,
}: Recording & Controls) {
  const { panel, labels, reviews, traces, scores, ideas, changes } = study;
  const { cases, sources } = panel;
  const [id, select] = useState(changes.changed[0]?.[0] || "J1");
  const [round, repeat] = useState(1);
  const [arm, choose] = useState("lesson");
  const task = present(cases.find((t) => t.id === id));
  const pair = traces.filter((t) => t.id === id && t.round === round);
  const row = present(pair.find((t) => t.arm === arm));
  const target = present(labels[id]);
  return (
    <section className="patternStudy">
      <h1>Does a lesson help Tess test a claim?</h1>
      <p>
        One shopper claim, two possible sources, one optional lookup. Compare
        the same investigation with and without a lesson from other merchants.
      </p>
      <div className="evNext">
        <div className="evMeta">12 cases · Two runs each · No activation</div>
        <h3>
          {changes.corrected.length} improved · {changes.regressed.length}{" "}
          worsened ·{" "}
          {scores.alone.eligible -
            changes.corrected.length -
            changes.regressed.length}{" "}
          unchanged in score
        </h3>
        <p>
          Tess matched both the source choice and the verdict on{" "}
          {scores.alone.matched} of {scores.alone.eligible} attempts with the
          short instruction and {scores.lesson.matched} of{" "}
          {scores.lesson.eligible} with the lesson.
        </p>
      </div>
      <button className="evBack" onClick={() => setStudy("failures")}>
        Compare ordinary investigation with explicit falsification
      </button>
      <Scorecard scores={scores} />
      <details>
        <summary>Did either lesson help across merchants?</summary>
        {Object.entries(study.evidence).map(([topic, e]) => (
          <div key={topic}>
            <h3>
              {topic === "pods" ? "Machine compatibility" : "Accessory pricing"}
            </h3>
            <p>
              {e.cases} cases · {e.merchants.join(", ")}
            </p>
            <p>
              Improved in both runs on {e.repeated.length} cases across{" "}
              {e.benefiting_merchants.length} merchants. {e.regressions.length}{" "}
              regressions.
            </p>
          </div>
        ))}
        <p>
          Each case counts once under the merchant of its initial note. A
          repeated improvement requires both runs to correct a source choice or
          verdict without introducing another error.
        </p>
      </details>
      <h2>Did the lesson change the starting prediction?</h2>
      <p>
        In {study.predictions.eligible} paired attempts with a decisive
        reference and a required lookup, the lesson moved the prediction toward
        the reference{" "}
        {study.predictions.toward.length === 1
          ? "once"
          : study.predictions.toward.length + " times"}{" "}
        and away from it {study.predictions.away.length} times. These were
        forced guesses before the lookup. This exploratory check is separate
        from the final score.
      </p>
      <div className="evActions">
        {(["toward", "away"] as const).flatMap((direction) =>
          study.predictions[direction].map(([key, run]) => (
            <button
              key={key + run}
              onClick={() => {
                select(key);
                repeat(run);
                choose("lesson");
              }}
            >
              {direction === "toward" ? "Toward" : "Away"} · {key} · Run {run}
            </button>
          )),
        )}
      </div>
      <div className="evGrid">
        <div className="evChoices">
          {cases.map((c) => (
            <button
              key={c.id}
              aria-pressed={c.id === id}
              onClick={() => select(c.id)}
            >
              <strong>
                {c.id} · {present(sources[c.start]).merchant}
              </strong>
              <small>{c.claim}</small>
              {changes.changed.some(([key]) => key === c.id) && (
                <small>Decision changed</small>
              )}
            </button>
          ))}
        </div>
        <div className="evDetail">
          <div className="evMeta">
            {id} · {task.market} · {task.topic}
          </div>
          <h2>{task.claim}</h2>
          <div className="evActions">
            {[1, 2].map((i) => (
              <button
                key={i}
                aria-pressed={i === round}
                onClick={() => repeat(i)}
              >
                Run {i}
              </button>
            ))}
          </div>
          <div className="evActions">
            {Object.entries(names).map(([k, v]) => (
              <button
                key={k}
                aria-pressed={arm === k}
                onClick={() => choose(k)}
              >
                {v}
              </button>
            ))}
          </div>
          <div aria-live="polite">
            {pair.every((t) => t.plan) && (
              <p>
                Starting predictions ·{" "}
                {Object.entries(names)
                  .map(
                    ([k, v]) =>
                      v +
                      " — " +
                      verdicts[
                        present(pair.find((t) => t.arm === k)).plan.prediction
                      ],
                  )
                  .join(" / ")}
              </p>
            )}
            <p>
              {row.route ? "Source matched" : "Source missed"} ·{" "}
              {row.answer ? "Verdict matched" : "Verdict missed"}
            </p>
            <Journey
              row={row}
              task={task}
              sources={sources}
              idea={present(ideas[task.topic])}
            />
          </div>
          <details>
            <summary>Independent reference and both reviews</summary>
            <p>
              {target.action === "stop"
                ? "Stop without reading"
                : sources[target.action]?.title || "Source disputed"}{" "}
              · {verdicts[target.verdict] || "Verdict disputed"}
            </p>
            {Object.entries(reviews).map(([k, r]) => (
              <p key={k}>
                Reviewer {k.toUpperCase()} · {present(r[id]).reason}
              </p>
            ))}
            <p>Other notes available for this case</p>
            {task.menu
              .filter((k) => k !== row.action)
              .map((k) => (
                <Note key={k} note={present(sources[k])} />
              ))}
          </details>
        </div>
      </div>
      <p>
        Compiled {panel.compiled}. Two AI reviewers independently labelled
        authored claims using the same public summaries. Links open the original
        sites, which may have changed. This replay measures decisions on saved
        evidence. Human review and shopper outcomes are still pending.
      </p>
      <button className="evBack" onClick={() => setStudy("generalisation")}>
        See where the lessons came from
      </button>
    </section>
  );
}
