import type { ReaderRecording } from "./features/lab/viewer";
import { useState } from "react";

export default function ReaderLab({ run }: ReaderRecording) {
  const [misses, filter] = useState(false);
  const correct = run.filter((r) => r.assessment.verdict === r.expected).length;
  const offline = run.filter((r) => r.literal === r.expected).length;
  const visible = run.filter(
    (r) => !misses || r.assessment.verdict !== r.expected,
  );
  return (
    <section className="reader-lab">
      <h2>Does the cited passage support the claim?</h2>
      <p>
        Recorded trial · GPT-6.1 Terra · {run.length} fictional UK cases.
        Exploring this page makes no model calls. The reader received a claim
        and a source without the expected label.
      </p>
      <div className="quality">
        <h3>
          Terra matched {correct} of {run.length} labels
        </h3>
        <p>
          The literal check matched {offline}. It only supports an exact repeat
          of the entire passage. Otherwise it returns insufficient evidence.
        </p>
        <p>
          Terra found three of four contradictions. It abstained on the mixed
          pack. These examples test behaviour on a small set of authored cases.
        </p>
        <button aria-pressed={misses} onClick={() => filter(!misses)}>
          {misses ? "Show all cases" : "Show Terra disagreements"}
        </button>
      </div>
      {visible.map((r) => (
        <details key={r.case} open={misses}>
          <summary>
            {r.claim}
            <span>{r.assessment.verdict}</span>
          </summary>
          <p>
            {r.product} · {r.elapsed_ms} ms
          </p>
          <blockquote>{r.passage}</blockquote>
          <p>
            Expected · {r.expected}
            <br />
            Literal · {r.literal}
            <br />
            Terra · {r.assessment.verdict}
          </p>
          <p>{r.assessment.message}</p>
          {r.assessment.quote && <p>Source excerpt · “{r.assessment.quote}”</p>}
        </details>
      ))}
    </section>
  );
}
