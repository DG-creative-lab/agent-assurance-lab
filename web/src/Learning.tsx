import type { EvidenceState, Memory } from "./features/evidence/contracts";
import type { Artefact } from "./features/chat/contracts";
type LearningProps = {
  standalone: boolean;
  state: EvidenceState;
  api: (
    action: "validation-memory",
    fields: { revision: number },
  ) => Promise<Memory>;
  feedback: (fields: Record<string, unknown>) => Promise<unknown>;
  openItem: (item: Artefact) => void;
  focus?: string | null;
  openProject: () => void;
};
import { ReaderHistory } from "./Reader";
import React, { useEffect, useState } from "react";
import { ArrowRight, RefreshCw, Workflow } from "lucide-react";
import { fields, decisionLabels } from "./ClaimCheck";
import SystemMap from "./SystemMap";
import "./learning.css";

const when = (value: string) =>
  new Date(value).toLocaleString("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
  });
const wording: Record<string, string> = {
  consistent: "Consistent with prediction",
  inconsistent: "Against prediction",
  unclear: "Inconclusive",
};
function Observation({
  item,
  openItem,
}: {
  item?: Artefact;
  openItem: LearningProps["openItem"];
}) {
  if (item?.kind !== "investigation") return <p>Observation unavailable</p>;
  const { capture, comparison } = item.data;
  return (
    <div className="linkedObservation">
      <small>
        {capture.surface} · {capture.market} · {capture.captured} ·{" "}
        {capture.source}
      </small>
      <p>{capture.question}</p>
      <blockquote>{capture.answer}</blockquote>
      <p>Buyer feedback · {comparison.feedback || "Unknown"}</p>
      <button type="button" onClick={() => openItem(item)}>
        Open observation <ArrowRight />
      </button>
    </div>
  );
}

function Episode({
  item,
  state,
  info,
  feedback,
  openItem,
}: Pick<LearningProps, "state" | "feedback" | "openItem"> & {
  item: NonNullable<EvidenceState["validation_cases"]>[number];
  info?: Memory["statuses"][string];
}) {
  const { claim, result, prediction } = item;
  const notes = (state.validation_notes || [])
    .filter((n) => n.case === item.id)
    .reverse();
  const base = state.artefacts
    .filter((a) => a.kind === "investigation")
    .find((a) => a.id === item.observation);
  const later = base
    ? state.artefacts
        .filter((a) => a.kind === "investigation")
        .filter(
          (a) =>
            a.kind === "investigation" &&
            a.parent === base.id &&
            a.created > item.created &&
            a.data.capture.market.trim().toLowerCase() ===
              claim.market.toLowerCase() &&
            a.data.capture.captured >= base.data.capture.captured,
        )
    : [];
  const [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [retest, link] = useState(""),
    [expected, choose] = useState("");
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget,
      data = new FormData(form);
    wait(true);
    fail("");
    try {
      await feedback({
        case: item.id,
        expected,
        reason: data.get("reason"),
        retest: retest || null,
        outcome: data.get("outcome") || null,
      });
      form.reset();
      choose("");
      link("");
    } catch (e) {
      fail(e instanceof Error ? e.message : "Unavailable");
    } finally {
      wait(false);
    }
  }
  return (
    <article className="episode">
      <small>
        {when(item.created)} · {item.actor} · {result.policy}
      </small>
      <h2>
        {claim.product} · {claim.market} {claim.sku}
      </h2>
      <p>
        {fields[claim.field]} · {claim.value || "Lookup"} ·{" "}
        <b>{decisionLabels[item.decision]}</b>
      </p>
      <p>{result.reason}</p>
      {result.citations.map((c) => (
        <small key={c.id} className="memoryCitation">
          {c.name} · {c.source} · {c.value} · Review by {c.review_by}
        </small>
      ))}
      <p className="memoryStatus">
        {!info
          ? "Replay unavailable"
          : !info.fresh
            ? "Evidence or policy changed. Current decision · " +
              decisionLabels[info.current] +
              ". Earlier labels are excluded."
            : info.hint
              ? "Analyst feedback · " +
                info.hint.status +
                (info.hint.expected
                  ? " · " + decisionLabels[info.hint.expected]
                  : "")
              : "Awaiting analyst feedback"}
      </p>
      {base && (
        <>
          <h3>Original observation</h3>
          <Observation item={base} openItem={openItem} />
        </>
      )}
      {prediction && (
        <>
          <h3>Prediction</h3>
          <p>{prediction}</p>
        </>
      )}
      <h3>Analyst feedback</h3>
      <p className="quiet">
        What should Tess have decided with the original evidence? This label
        stays in the project. It cannot certify a fact or change a policy.
      </p>
      <form onSubmit={submit}>
        <label>
          Expected decision
          <select
            required
            value={expected}
            onChange={(e) => {
              choose(e.target.value);
              link("");
            }}
          >
            <option value="">Choose a decision</option>
            {[
              "hold",
              "ask_sku",
              ...(claim.value ? ["supported", "contradicted"] : ["found"]),
              ...(notes.length ? ["withdraw"] : []),
            ].map((k) => (
              <option key={k} value={k}>
                {decisionLabels[k]}
              </option>
            ))}
          </select>
        </label>
        {base && expected !== "withdraw" && (
          <>
            {later.length ? (
              <label>
                Later retest
                <select value={retest} onChange={(e) => link(e.target.value)}>
                  <option value="">No retest linked</option>
                  {later.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.data.capture.surface} · {a.data.capture.captured} ·{" "}
                      {a.data.capture.question}
                    </option>
                  ))}
                </select>
              </label>
            ) : (
              <small>
                Open the original observation and record a retest to evaluate
                this prediction.
              </small>
            )}
            {retest && (
              <>
                <Observation
                  item={later.find((a) => a.id === retest)}
                  openItem={openItem}
                />
                <label>
                  Prediction assessment
                  <select name="outcome" defaultValue="unclear">
                    {Object.entries(wording).map(([k, v]) => (
                      <option value={k} key={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                </label>
              </>
            )}
          </>
        )}
        <label>
          Reason
          <textarea
            required
            rows={2}
            maxLength={600}
            name="reason"
            placeholder="What evidence or assumption matters here?"
          />
        </label>
        <button className="primary" disabled={busy}>
          Save feedback
        </button>
        {error && <p role="alert">{error}</p>}
      </form>
      {notes.map((n, i) => (
        <div className="noteEntry" key={n.id}>
          <small>
            {!i ? "Latest" : "Earlier"} · {when(n.created)} · {n.actor}
          </small>
          <p>
            <b>{decisionLabels[n.expected]}</b> · {n.reason}
          </p>
          {n.retest && (
            <>
              <p>Analyst assessment · {wording[n.outcome ?? ""]}</p>
              <Observation
                item={state.artefacts.find((a) => a.id === n.retest)}
                openItem={openItem}
              />
            </>
          )}
        </div>
      ))}
    </article>
  );
}

export default function Learning({
  standalone,
  state,
  api,
  feedback,
  openItem,
  focus,
  openProject,
}: LearningProps) {
  const cases = [...(state.validation_cases || [])].reverse();
  const [map, toggle] = useState(standalone),
    [active, pick] = useState(focus || cases[0]?.id),
    [report, set] = useState<Memory | null>(null),
    [error, fail] = useState(""),
    [tick, rerun] = useState(0);
  const item = cases.find((c) => c.id === active) || cases[0];
  useEffect(() => {
    if (map || !item) return;
    let alive = true;
    set(null);
    fail("");
    api("validation-memory", { revision: state.revision })
      .then((data) => {
        if (alive) set(data);
      })
      .catch((e) => {
        if (alive) fail(e instanceof Error ? e.message : "Unavailable");
      });
    return () => {
      alive = false;
    };
  }, [map, api, state.revision, tick, !!item]);
  return (
    <div className="wide learning">
      <div className="kicker">
        <Workflow /> {standalone ? "System map" : state.name}
      </div>
      <h1>{map ? "How Tess learns" : "Validation memory"}</h1>
      {!standalone && (
        <div className="switcher">
          <button aria-pressed={!map} onClick={() => toggle(false)}>
            Project checks
          </button>
          <button aria-pressed={map} onClick={() => toggle(true)}>
            System map
          </button>
        </div>
      )}
      {!map && <ReaderHistory state={state} openItem={openItem} />}
      {map ? (
        <SystemMap />
      ) : !item ? (
        <section className="systemText">
          <h2>No saved merchant checks yet</h2>
          <p>
            Open Check a claim in this project. Save the decision and optionally
            link an observation and a prediction.
          </p>
          <button onClick={openProject}>
            Go to project <ArrowRight />
          </button>
        </section>
      ) : (
        <>
          <div className="memoryToolbar">
            <label>
              Saved checks
              <select value={item.id} onChange={(e) => pick(e.target.value)}>
                {cases.map((c, i) => (
                  <option key={c.id} value={c.id}>
                    #{cases.length - i} · {c.claim.product} ·{" "}
                    {fields[c.claim.field]} · {c.claim.market} {c.claim.sku}
                  </option>
                ))}
              </select>
            </label>
            <button onClick={() => rerun((t) => t + 1)}>
              <RefreshCw />
              Replay checks
            </button>
          </div>
          {error ? (
            <p role="alert">{error}</p>
          ) : !report ? (
            <p>Rechecking current evidence…</p>
          ) : (
            <>
              <details className="patterns">
                <summary>
                  Regression candidates · {report.regressions.length}
                </summary>
                <p>
                  Each distinct, current challenge counts once. Disputes and
                  changed sources stay in the history. Test proposed changes on
                  independent cases before judging their impact.
                </p>
                {report.patterns.map((p) => (
                  <p key={[p.field, p.actual, p.expected].join("-")}>
                    <b>
                      {p.count} × {fields[p.field]}
                    </b>{" "}
                    · {decisionLabels[p.actual]} → {decisionLabels[p.expected]}
                    <br />
                    <small>
                      Applying that change to all such decisions in this
                      labelled sample would break {p.regressions} current
                      matches and leave {p.other} other misses. No change
                      applied.
                    </small>
                  </p>
                ))}
                {report.regressions.map((r) => (
                  <button key={r.case} onClick={() => pick(r.case)}>
                    Inspect {cases.find((c) => c.id === r.case)?.claim.product}{" "}
                    · {fields[r.field]} <ArrowRight />
                  </button>
                ))}
              </details>
              <Episode
                key={item.id}
                item={item}
                state={state}
                info={report.statuses[item.id]}
                feedback={feedback}
                openItem={openItem}
              />
            </>
          )}
        </>
      )}
    </div>
  );
}
