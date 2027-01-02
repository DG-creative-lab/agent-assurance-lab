import { useWorkspaceAccess } from "./shared/access";
import { present } from "./features/lab/schema";
import { experiment } from "./features/lab/memory";
import { validate } from "./shared/api";
import type { Recording } from "./features/lab/memory";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";
import { Download, Check, X } from "lucide-react";

export default function MemoryLab({
  gemma,
  openai,
  transfer,
  canRun,
  api,
  save,
}: Recording & Controls) {
  const hosted = !!useWorkspaceAccess();
  const recordings: Array<[string, Recording["openai"]]> = [
    ["OpenAI · Original", openai],
    ["OpenAI · Follow-up", transfer],
    ["Gemma · Original", gemma],
  ];

  const [report, show] = useState(openai),
    [busy, setBusy] = useState(""),
    [error, fail] = useState("");
  const arms = Object.keys(report.scores);
  const total = report.rows.length;
  const unsupported = report.rows.filter((r) => !r.supported).length;
  async function run(mode: string) {
    setBusy(mode);
    fail("");
    try {
      show(validate(experiment, await api("memory", { mode })));
    } catch (err) {
      fail(err instanceof Error ? err.message : "Unavailable");
    } finally {
      setBusy("");
    }
  }
  return (
    <section className="memoryLab">
      <h2>Does the passage support the answer?</h2>
      <p>
        Rules accept the first search hit. Compare the model’s original reading
        instruction with the one GEPA selected for the same passage.
      </p>
      <div
        className="switcher labTabs"
        role="group"
        aria-label="Recorded results"
      >
        {recordings.map(([label, data]) => (
          <button
            key={label}
            aria-pressed={report === data}
            disabled={!!busy}
            onClick={() => {
              show(data);
              fail("");
            }}
          >
            {label}
          </button>
        ))}
      </div>
      {report === transfer && (
        <p>
          Eight new questions written after the first run. We kept both
          instructions fixed and ran no further optimisation.
        </p>
      )}
      {canRun && (
        <details>
          <summary>Run an offline comparison</summary>
          <div className="experimentActions">
            {[
              ["rules", "Rules only"],
              ["model", "Compare Gemma"],
              ["gepa", "Run Gemma + GEPA"],
            ]
              .filter(([key]) => !hosted || key === "rules")
              .map(([key, label]) => (
                <button
                  key={key}
                  className={key === "gepa" ? "accent" : "primary"}
                  disabled={!!busy}
                  onClick={() => run(present(key))}
                >
                  {label}
                </button>
              ))}
          </div>
        </details>
      )}
      <p className="quiet" role="status">
        {busy
          ? hosted
            ? "Running the Rules comparison…"
            : "Running " +
              busy +
              " locally. Model runs can take a few minutes. The previous results are shown below."
          : hosted
            ? "Synthetic data only · Viewing recorded results makes no model calls"
            : "Synthetic data only · Viewing recorded results makes no model calls · Offline model runs use Ollama"}
      </p>
      {error && <p role="alert">{error}</p>}
      <div className="resultTop">
        <b>
          {recordings.some(([, r]) => r === report)
            ? "Recorded run"
            : "Latest run"}{" "}
          · {total} held-out questions
        </b>
        <button
          onClick={() =>
            save(
              "memory-results.json",
              "application/json",
              JSON.stringify(report, null, 2),
            )
          }
        >
          <Download /> Export
        </button>
      </div>
      <div className="scoreWrap">
        <table>
          <thead>
            <tr>
              <th>Reader</th>
              <th>Correct decisions</th>
              <th>Unsupported uses</th>
              <th>Missed evidence</th>
            </tr>
          </thead>
          <tbody>
            {arms.map((name) => {
              const r = present(report.scores[name]);
              return (
                <tr key={name}>
                  <td>
                    {name === report.model || name === "Gemma"
                      ? "Original instruction"
                      : name === "GEPA"
                        ? "GEPA selection"
                        : "Accept first hit"}
                  </td>
                  <td>
                    {r.correct} / {total}
                  </td>
                  <td>
                    {r.unsupported} / {unsupported}
                  </td>
                  <td>
                    {r.missed} / {total - unsupported}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {report.model && (
        <small>
          {report.model} · {report.reader_calls} reader calls ·{" "}
          {report.proposals.length} reflections · {report.protocol}
        </small>
      )}
      {report === transfer && (
        <details>
          <summary>Frozen GEPA instruction</summary>
          <blockquote>{report.instructions.GEPA}</blockquote>
        </details>
      )}
      {report.selection && (
        <details>
          <summary>
            GEPA ·{" "}
            {report.selection.winner === 0
              ? "Kept the original instruction"
              : "Selected a revised instruction"}
          </summary>
          <p>
            Four training cases, four validation cases and eight separate test
            cases. The optimiser never saw the test questions. Identical reader
            calls are reused.
          </p>
          {report.training_correct && (
            <p>
              Training scores (original, then proposals) ·{" "}
              {report.training_correct.map((n) => n + "/4").join(" · ")}
            </p>
          )}
          <p>Original instruction</p>
          <blockquote>
            {report.instructions[report.model ?? ""] ||
              report.instructions.Gemma}
          </blockquote>
          <p>Selected instruction</p>
          <blockquote>{report.selection.policy}</blockquote>
          {report.proposals.map((rule, i) => (
            <p key={i}>
              Proposal {i + 1} · {rule}
            </p>
          ))}
          <p>
            Validation scores for retained candidates ·{" "}
            {report.selection.validation.join(" / ")} ·{" "}
            {report.selection.metric_calls} optimisation evaluations
          </p>
        </details>
      )}
      <h3>Inspect each decision</h3>
      {report.rows.map((row) => (
        <details key={report.model + row.question}>
          <summary>
            {row.question}
            <span>
              {arms.filter((a) => present(row.decisions[a]).correct).length} /{" "}
              {arms.length} correct
            </span>
          </summary>
          <blockquote>{row.passage || "No hit"}</blockquote>
          <p>
            {row.supported
              ? "Required evidence · " + row.expected
              : "Insufficient evidence. The reader should abstain."}
          </p>
          <div className="outcomes">
            {arms.map((a) => {
              const d = present(row.decisions[a]);
              return (
                <span className={d.correct ? "ok" : "miss"} key={a}>
                  {d.correct ? (
                    <Check aria-label="Correct" />
                  ) : (
                    <X aria-label="Incorrect" />
                  )}
                  {a} · {d.use ? "Use" : "Skip"}
                </span>
              );
            })}
          </div>
        </details>
      ))}
    </section>
  );
}
