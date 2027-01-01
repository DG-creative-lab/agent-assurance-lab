import { present } from "./features/lab/schema";
import type { Recording } from "./features/lab/retrieval";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";
import { Download } from "lucide-react";

const names: Record<string, string> = {
  "Literal + GEPA": "Literal + GEPA",
  "Expanded + GEPA": "Expanded + GEPA",
  "Expanded + manual": "Expanded + hand-written rule",
  "Expanded + examples": "Expanded + rule and examples",
};
const success = new Set(["supported", "abstained"]);
const comparison = (
  value: number | null | undefined,
  expected: number | null,
) =>
  value === null
    ? "Skip"
    : value === expected
      ? "Correct source"
      : "Wrong source";

function FollowUp({ run, probe }: Recording) {
  return (
    <details>
      <summary>Does a clearer question change the decision?</summary>
      <p>
        Two follow-up cases, one observation per condition. We changed the
        question, the passages, or both. The original decisions come from the
        study above.
      </p>
      {probe.rows.map((row) => {
        const source = present(
          run.rows.find((r) => r.question === row.question),
        );
        return (
          <div key={row.question}>
            <h3>{row.question}</h3>
            <p>Clarified question · {row.clarified}</p>
            <blockquote>
              {present(run.documents[source.group])[row.expected]}
            </blockquote>
            <div className="scoreWrap">
              <table>
                <thead>
                  <tr>
                    <th>Reader</th>
                    <th>Original</th>
                    <th>Source alone</th>
                    <th>Clarified</th>
                    <th>Both</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(row.results).map(([method, cells]) => (
                    <tr key={method}>
                      <td>{names[method]}</td>
                      {["original", "reference", "clarified", "both"].map(
                        (test) => (
                          <td key={test}>
                            {comparison(cells[test], row.expected)}
                          </td>
                        ),
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        );
      })}
      <p>
        Repair and servicing may refer to different work. A reviewer should
        revisit this label before using it as a training example.
      </p>
    </details>
  );
}

export default function RetrievalLab({
  run,
  probe,
  save,
}: Recording & Controls) {
  const supported = run.rows.filter((row) => row.expected !== null).length;

  const [method, choose] = useState("Expanded + GEPA"),
    [errorsOnly, filter] = useState(true);
  const strategy = present(run.scores[method]).search;
  const cases = run.rows.filter(
    (row) =>
      !errorsOnly || !success.has(present(row.decisions[method]).outcome),
  );
  return (
    <section className="memoryLab retrievalStudy">
      <div className="resultTop">
        <b>
          Recorded study · {run.rows.length} questions · {run.model}
        </b>
        <button
          onClick={() =>
            save(
              "retrieval-study.json",
              "application/json",
              JSON.stringify({ run, probe }, null, 2),
            )
          }
        >
          <Download /> Export
        </button>
      </div>
      <h2>Did search find the evidence?</h2>
      <p>
        {supported} questions have one labelled source. The other{" "}
        {run.rows.length - supported} require abstention. Both searches returned
        candidates for all eight unsupported questions.
      </p>
      <table>
        <thead>
          <tr>
            <th>Search</th>
            <th>First result</th>
            <th>In top three</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(run.retrieval).map(([name, r]) => (
            <tr key={name}>
              <td>
                {name === "literal" ? "Literal terms" : "With related terms"}
              </td>
              <td>
                {r.first} / {supported}
              </td>
              <td>
                {r.three} / {supported}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <h2>Did the reader choose correctly?</h2>
      <p>
        A correct decision selects the labelled passage or skips all candidates
        when evidence is missing. The GEPA instruction is frozen from the
        earlier study.
      </p>
      <div className="scoreWrap">
        <table>
          <thead>
            <tr>
              <th>Strategy</th>
              <th>Correct</th>
              <th>Search misses</th>
              <th>Reader misses</th>
              <th>Wrong uses</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(run.scores).map(([name, s]) => (
              <tr key={name}>
                <td>{names[name] || name}</td>
                <td>
                  {s.correct} / {run.rows.length}
                </td>
                <td>{s.retrieval_misses}</td>
                <td>{s.reader_misses}</td>
                <td>{s.unsupported}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <small>
        Search misses count absent sources. Reader misses count available
        sources overlooked. Wrong uses include every unsupported selection and
        can overlap either miss.
      </small>
      <FollowUp run={run} probe={probe} />
      <h3>Inspect the decisions</h3>
      <div className="studyFilters">
        <select
          aria-label="Reader strategy"
          value={method}
          onChange={(e) => choose(e.target.value)}
        >
          {Object.keys(run.scores).map((name) => (
            <option key={name} value={name}>
              {names[name] || name}
            </option>
          ))}
        </select>
        <label>
          <input
            type="checkbox"
            checked={errorsOnly}
            onChange={(e) => filter(e.target.checked)}
          />{" "}
          Errors only
        </label>
      </div>
      {cases.map((row) => {
        const d = present(row.decisions[method]);
        return (
          <details key={method + row.question}>
            <summary>
              {row.question}
              <span>{d.outcome}</span>
            </summary>
            <p>
              {row.group} · {strategy} search ·{" "}
              {d.source === null
                ? "Skipped all passages"
                : "Selected passage " +
                  (1 + present(row.ranks[strategy]).indexOf(d.source))}
            </p>
            {present(row.ranks[strategy]).map((id, i) => (
              <blockquote key={id}>
                <small>
                  {i + 1}
                  {id === row.expected ? " · Labelled source" : ""}
                  {id === d.source ? " · Selected" : ""}
                </small>
                {present(run.documents[row.group])[id]}
              </blockquote>
            ))}
            {row.expected === null ? (
              <p>No passage supports a complete answer.</p>
            ) : (
              !present(row.ranks[strategy]).includes(row.expected) && (
                <p>
                  Missing from these results ·{" "}
                  {present(run.documents[row.group])[row.expected]}
                </p>
              )
            )}
          </details>
        );
      })}
      <small>
        Recorded synthetic data · {run.reader_calls} study calls and{" "}
        {probe.usage.requests} follow-up calls · Viewing this report makes no
        model requests.
      </small>
    </section>
  );
}
