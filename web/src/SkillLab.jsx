import React, { useState } from "react";

const seconds = (ms) => (ms / 1000).toFixed(2) + " s";
const percent = (n) => (n == null ? "Unknown" : Math.round(100 * n) + "%");

function Scores({ labels, scores }) {
  return (
    <div className="tableWrap skillScores">
      <table>
        <thead>
          <tr>
            <th>Reader</th>
            <th>Matches</th>
            <th>Abstained</th>
            <th>False decisions</th>
            <th>p95</th>
            <th>Tokens / read</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(scores).map(([key, s]) => (
            <tr key={key}>
              <th scope="row">{labels[key]}</th>
              <td data-label="Matches">
                {s.correct}/{s.n}
              </td>
              <td data-label="Abstained">{s.abstentions}</td>
              <td data-label="False decisions">{s.unsafe}</td>
              <td data-label="p95">{seconds(s.p95_ms)}</td>
              <td data-label="Tokens / read">{s.mean_tokens.toFixed(1)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <small>
        False decisions are incorrect claims of support or contradiction.
      </small>
    </div>
  );
}

export default function SkillLab({ study, save }) {
  const { report, cases } = study;
  const { gate, winner, limits, instructions, binding } = report;
  const labels = {
    baseline: "Packaged " + binding.version,
    manual: "Hand-written",
    "gepa-1": "GEPA 1",
    "gepa-2": "GEPA 2",
  };

  const [arm, select] = useState(winner);
  const [filter, setFilter] = useState("all");
  const { baseline, candidate } = gate;
  const change = (candidate.mean_tokens / baseline.mean_tokens - 1) * 100;
  const tokens = [...report.rows, ...report.reflections].reduce(
    (n, r) => n + r.input_tokens + r.output_tokens,
    0,
  );
  return (
    <section className="memoryLab">
      <h2>Should Tess change how she reads a claim?</h2>
      <p>
        {binding.name} · {binding.model} · {report.started.slice(0, 10)} ·
        Recorded experiment. Exploring these fictional cases makes no model
        requests.
      </p>
      <div className="quality">
        <h3>
          {gate.status === "hold"
            ? "Keep version " + binding.version
            : "Ready for review"}
        </h3>
        <p>
          Both readers matched all {candidate.n} held-out labels.{" "}
          {labels[winner]} used {change.toFixed(1)}% more tokens per passage.
          Its observed latency was lower, but twelve examples are too few to
          establish a speed advantage.
        </p>
        <Scores labels={labels} scores={{ baseline, [winner]: candidate }} />
        <details>
          <summary>Release criteria and measurements</summary>
          <p>
            Require {percent(limits.precision)} precision and at least{" "}
            {percent(limits.recall)} recall separately for support and
            contradiction. Both readers reached 100% on each measure. Four cases
            correctly lacked sufficient evidence.
          </p>
          <p>
            Minimum decisive coverage {percent(limits.coverage)} · observed{" "}
            {percent(candidate.coverage)}. Limit p95 to {seconds(limits.p95_ms)}{" "}
            and mean usage to {limits.mean_tokens} tokens. Reject failures,
            false decisive claims and regressions on individual cases.
          </p>
          <p>
            With those conditions met, require more correct answers or at least{" "}
            {percent(limits.min_saving)} fewer tokens. Token volume is a cost
            proxy. This report records the decision at study time. Only a local
            operator can approve a release.
          </p>
          <small>
            {report.requests} of {report.budget} allowed calls ·{" "}
            {tokens.toLocaleString()} tokens including training and reflection.
          </small>
        </details>
      </div>
      <h3>How the challenger was chosen</h3>
      <p>
        GEPA used feedback from three training examples and retained the
        packaged instructions. On six development cases all four versions tied
        on accuracy. Tess tested the least token-intensive eligible alternative
        against the original.
      </p>
      <Scores labels={labels} scores={report.development} />
      <div className="quality">
        <div
          className="quality-tabs"
          role="group"
          aria-label="Instruction revision"
        >
          {Object.keys(instructions).map((key) => (
            <button
              key={key}
              aria-pressed={key === arm}
              onClick={() => select(key)}
            >
              {labels[key]}
            </button>
          ))}
        </div>
        <small>
          {arm === "baseline"
            ? "Original instructions"
            : "Added to the original"}{" "}
          · {report.digests[arm].slice(0, 12)}
        </small>
        <blockquote>
          {arm === "baseline"
            ? instructions[arm]
            : instructions[arm].slice(instructions.baseline.length)}
        </blockquote>
      </div>
      <div className="resultTop">
        <h3>Inspect the paired cases</h3>
        <button
          onClick={() =>
            save(
              "passage-study-v1.json",
              "application/json",
              JSON.stringify(study, null, 2),
            )
          }
        >
          Export study
        </button>
      </div>
      <div className="quality-tabs" role="group" aria-label="Expected outcome">
        {["all", "supports", "contradicts", "insufficient"].map((key) => (
          <button
            key={key}
            aria-pressed={key === filter}
            onClick={() => setFilter(key)}
          >
            {key === "all" ? "All cases" : key[0].toUpperCase() + key.slice(1)}
          </button>
        ))}
      </div>
      {cases.holdout
        .filter((c) => filter === "all" || c.expected === filter)
        .map((c) => (
          <details key={c.id} className="quality">
            <summary>
              {c.input.claim}
              <small>
                {c.input.product} · Expected {c.expected}
              </small>
            </summary>
            <blockquote>{c.input.passage}</blockquote>
            {report.rows
              .filter((r) => r.id === c.id)
              .map((r) => (
                <p key={r.arm}>
                  <strong>{labels[r.arm]}</strong> · {r.prediction} ·{" "}
                  {seconds(r.ms)} · {r.input_tokens + r.output_tokens} tokens
                  <small>
                    {r.quote
                      ? "“" + r.quote + "”"
                      : "Reason recorded as " + r.reason}
                  </small>
                </p>
              ))}
          </details>
        ))}
    </section>
  );
}
