import { present } from "./features/lab/schema";
import type { Recording } from "./features/lab/merchant";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";
import { Trace, outcomes } from "./Investigation";

const channels: Record<string, string> = {
  overview: "Google AI Overview",
  ai_mode: "Google AI Mode",
  mini: "GPT-5.4 mini",
  terra: "GPT-6.1 Terra",
};
function firstPass(r: Recording["cases"][number] & Recording["runs"][number]) {
  return {
    ...r,
    calls: r.calls.slice(0, 1),
    steps: r.steps.slice(0, 1),
    decision: r.first_pass,
  };
}
export default function MerchantLab({ cases, runs }: Recording & Controls) {
  const trials = cases.map((item, i) => ({ ...item, ...present(runs[i]) }));

  const [filter, setFilter] = useState("all");
  const [single, setSingle] = useState(false);
  const sample = single ? trials.map(firstPass) : trials;
  const calls = sample.flatMap((r) => r.calls);
  const seconds =
    calls.reduce((total, item) => total + item.elapsed_ms, 0) / 1000;
  const agreed = sample.filter((r) => r.expected === r.decision.action).length;
  const filters = {
    all: "All cases",
    extra: "Two passages available",
    miss: "Disagreement",
  };
  const visible = sample.filter(
    (x) =>
      filter === "all" ||
      (filter === "extra"
        ? x.sources.length > 1
        : x.expected !== x.decision.action),
  );
  return (
    <section className="merchant-lab">
      <p>UK coffee pods · 27–28 December 2026 · Recorded replay</p>
      <p>
        We retained 65 answers from 80 attempts. These selected excerpts cover
        all ten questions. Tess read short notes prepared from public merchant
        pages after the study. The quoted evidence comes from those notes. No
        API calls run here.
      </p>
      <div className="quality">
        <div
          className="quality-tabs"
          role="group"
          aria-label="Reading strategy"
        >
          <button aria-pressed={!single} onClick={() => setSingle(false)}>
            Up to two passages
          </button>
          <button aria-pressed={single} onClick={() => setSingle(true)}>
            First passage only
          </button>
        </div>
        <div className="study-metrics" aria-live="polite">
          <span>
            <strong>
              {agreed}/{trials.length}
            </strong>
            Label matches
          </span>
          <span>
            <strong>{calls.length}</strong>Terra requests
          </span>
          <span>
            <strong>{seconds.toFixed(1)} s</strong>Combined time
          </span>
        </div>
        <p>
          {single
            ? "This replay uses the first result from each recorded case. It produces the same decisions with seven fewer requests."
            : "Seven second reads changed no decisions and added 14.6 seconds of combined request time."}{" "}
          The missing machine case used a blank product scope and required no
          call.
        </p>
        <p>
          The provisional labels are developer judgements about the supplied
          notes. Historical stock, actual purchases and overall answer accuracy
          remain unknown.
        </p>
      </div>
      <div className="quality-tabs">
        {Object.entries(filters).map(([k, label]) => (
          <button
            key={k}
            aria-pressed={filter === k}
            onClick={() => setFilter(k)}
          >
            {label}
          </button>
        ))}
      </div>
      {visible.map((r) => (
        <details className="quality" key={r.index} open={filter === "miss"}>
          <summary>
            Q{r.q} · {r.claim.replaceAll("**", "")}
            <small>
              {outcomes[r.decision.action]} · {r.calls.length}{" "}
              {r.calls.length === 1 ? "read" : "reads"}
            </small>
          </summary>
          <p>{r.question}</p>
          <small>
            Original answer · {channels[r.channel]} · Round {r.repeat}
          </small>
          <p>
            Expected · {outcomes[r.expected]}
            <br />
            Tess · {outcomes[r.decision.action]}
          </p>
          <p>{r.decision.reason}</p>
          {!single && r.expected !== r.decision.action && (
            <p>
              The range warning rules out Vertuo. It uses “classic” where the
              claim also specifies “Original”. Check those statements separately
              before resolving this disagreement.
            </p>
          )}
          <Trace sources={r.sources} steps={r.steps} calls={r.calls} />
        </details>
      ))}
    </section>
  );
}
