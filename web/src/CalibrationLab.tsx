import { present, entries } from "./features/lab/schema";
type Study = Recording["study"];
type Round = Study["rounds"][number];
import type { Recording } from "./features/lab/calibration";
import type { Controls } from "./features/lab/viewer";
import React, { useState } from "react";

const actions: Record<string, string> = {
  support: "Support",
  contradict: "Contradict",
  investigate: "Look up",
  ask_product: "Ask which product",
  ask_market: "Ask which country",
  ask_variant: "Ask which version",
  ask_need: "Ask about priorities",
  hold: "Withhold",
  review: "Escalate conflict",
  failed: "Read failed",
};
const modes = {
  selective: "Tess chooses",
  stop: "Stop early",
  always: "Always look up",
};
const routes = {
  original: "Original hybrid",
  scoped_change: "Simplified hybrid",
  full: "Terra · minimal",
};
const path = (steps: string[]) => steps.map((s) => actions[s]).join(" → ");
const pct = (n: number | null) =>
  n == null ? "—" : (n * 100).toFixed(1) + "%";
function Table({
  title,
  headers,
  children,
}: {
  title: string;
  headers: string[];
  children: React.ReactNode;
}) {
  return (
    <div
      className="hybridResults"
      role="region"
      tabIndex={0}
      aria-label={title}
    >
      <table aria-label={title}>
        <thead>
          <tr>
            {headers.map((key) => (
              <th scope="col" key={key}>
                {key}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

function Journeys({ study, round }: { study: Study; round: Round }) {
  const [mode, select] = useState<keyof typeof modes>("selective"),
    [index, pick] = useState(2);
  const row = present(study.rows[index]),
    trial = present(round.paths[mode][index]),
    score = round.scores[mode];
  return (
    <>
      <Table
        title="Actions by policy"
        headers={[
          "Policy",
          "Right path",
          "Right outcome",
          "Lookups",
          "Questions",
          "Calls",
          "p95",
        ]}
      >
        {entries(modes).map(([key, name]) => {
          const s = round.scores[key];
          return (
            <tr key={key}>
              <th scope="row">{name}</th>
              <td>
                {s.paths}/{s.n}
              </td>
              <td>
                {s.final}/{s.n}
              </td>
              <td>{s.lookups.length}</td>
              <td>{s.asked.length}</td>
              <td>{s.calls}</td>
              <td>{(s.p95_ms / 1000).toFixed(2)} s</td>
            </tr>
          );
        })}
      </Table>
      <p>
        All three policies start with the same recorded assessment. A lookup
        adds a second assessment. Times sum the model calls on each path and
        exclude lookup and user time.
      </p>
      <div
        className="quality-tabs"
        role="group"
        aria-label="Continuation policy"
      >
        {entries(modes).map(([key, name]) => (
          <button
            key={key}
            aria-pressed={mode === key}
            onClick={() => select(key)}
          >
            {name}
          </button>
        ))}
      </div>
      <p>
        {score.errors.length === 0
          ? "Every path matched the reference. Tess asked four questions immediately and two after a lookup."
          : [
              [score.unnecessary, "unnecessary lookups"],
              [score.missed, "missed lookups"],
              [score.wrong_ask, "wrong questions"],
              [score.missed_ask, "missed questions"],
              [score.early_ask, "premature questions"],
              [score.late_ask, "delayed question"],
              [score.wrong_answer, "incorrect answers"],
              [score.failed, "failed reads"],
            ]
              .filter(([ids]) => ids?.length)
              .map(([ids, text]) => ids?.length + " " + text)
              .join(" · ")}
      </p>
      <div className="evGrid">
        <div className="evChoices">
          {study.rows.map((c, i) => (
            <button
              key={c.id}
              aria-pressed={i === index}
              onClick={() => pick(i)}
            >
              <strong>{c.question}</strong>
              <small>
                {score.errors.includes(c.id) ? "Path differs · " : ""}
                {path(present(round.paths[mode][i]).actual)}
              </small>
            </button>
          ))}
        </div>
        <div className="evDetail" key={row.id + mode}>
          <div className="evMeta">Expected · {path(trial.target)}</div>
          <h2>{row.question}</h2>
          {row.notes.map((note) => (
            <p key={note}>{note}</p>
          ))}
          {row.lookup && <p>Available · {row.lookup}</p>}
          <div className="evSteps">
            {trial.actual.map((act, i) => {
              const result = present(
                round.states.find((s) => s.id === row.id + (i ? "/after" : "")),
              ).result;
              return (
                <div key={i}>
                  {i === 1 && (
                    <p>
                      <b>Lookup result</b> · {row.later}
                    </p>
                  )}
                  <b>
                    {i + 1}. {actions[act]}
                  </b>
                  {result && (
                    <p>
                      Chance the evidence already settles the question ·{" "}
                      {result.sufficient_pct}%
                    </p>
                  )}
                  {result && result.choice !== act && (
                    <p>
                      Policy override · Terra proposed{" "}
                      {actions[result.choice]?.toLowerCase()}.
                    </p>
                  )}
                  {result?.quote && act === result.choice && (
                    <p>“{result.quote}”</p>
                  )}
                  {entries(study.questions).find(([k]) => k === act)?.[1] && (
                    <p>
                      Example question ·{" "}
                      {entries(study.questions).find(([k]) => k === act)?.[1]}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
          <div className="evNext">
            <b>
              {score.errors.includes(row.id)
                ? "Path differs from reference"
                : "Matches the expected path"}
            </b>
            <p>
              {trial.calls} model {trial.calls === 1 ? "call" : "calls"} ·{" "}
              {trial.tokens} tokens · {(trial.ms / 1000).toFixed(2)} s
            </p>
          </div>
        </div>
      </div>
    </>
  );
}

function Confidence({ round }: { round: Round }) {
  const c = round.calibration;
  return (
    <>
      <h2>Could the visible evidence settle the question?</h2>
      <p>
        Terra estimated the probability of having enough information before each
        step. The reference marked {c.sufficient} of {c.n} states sufficient.
        This includes hypothetical follow-ups even when Tess skipped the lookup.
      </p>
      <Table
        title="Forecast and observed sufficiency"
        headers={["Forecast range", "States", "Mean estimate", "Sufficient"]}
      >
        {c.bins.map((b) => (
          <tr key={b.low}>
            <th scope="row">
              {b.low === 0 ? "0–24%" : b.low === 25 ? "25–74%" : "75–100%"}
            </th>
            <td>{b.n}</td>
            <td>{pct(b.forecast)}</td>
            <td>{pct(b.observed)}</td>
          </tr>
        ))}
      </Table>
      <div className="evNext">
        <b>Brier score · {c.brier?.toFixed(4) ?? "—"}</b>
        <p>
          Lower is better. The score averages squared probability errors. A
          constant 50% estimate scores 0.25. Failed reads · {c.failed}. Too few
          middle-range estimates to set a threshold.
        </p>
      </div>
      <h2>States furthest from the reference</h2>
      <div className="evSteps">
        {round.states
          .filter((s) => s.result)
          .map((s) => ({
            ...s,
            error: Math.abs(
              s.result.sufficient_pct -
                (["support", "contradict"].includes(s.expected) ? 100 : 0),
            ),
          }))
          .sort((a, b) => b.error - a.error)
          .slice(0, 4)
          .map((s) => (
            <div key={s.id}>
              <b>{s.id.replace("/after", " · after lookup")}</b>
              <p>
                {s.result.sufficient_pct}% estimated sufficient · Expected{" "}
                {actions[s.expected]?.toLowerCase()} · Terra chose{" "}
                {actions[s.result.choice]?.toLowerCase()}
              </p>
            </div>
          ))}
      </div>
    </>
  );
}

function Merchant({
  study,
  index,
  setStudy,
}: {
  study: Study;
  index: number;
  setStudy: Controls["setStudy"];
}) {
  const { totals, outcomes } = study.merchant;
  return (
    <>
      <h2>Was it right to say “uncertain”?</h2>
      <p>
        These 24 UK merchant notes come from the earlier price study. A missing
        offer warrants uncertainty. A rule that bypassed the reader produced no
        model verdict.
      </p>
      <Table
        title="Uncertainty by route"
        headers={[
          "Route",
          "Correct assertions",
          "Appropriate",
          "Avoidable",
          "Wrong or unsupported",
          "Skipped",
        ]}
      >
        {entries(routes).map(([key, name]) => {
          const t = present(totals[key][index]);
          return (
            <tr key={key}>
              <th scope="row">{name}</th>
              <td>{t.correct}</td>
              <td>{t.appropriate}</td>
              <td>{t.avoidable}</td>
              <td>{t.wrong + t.unsupported}</td>
              <td>{t.bypassed}</td>
            </tr>
          );
        })}
      </Table>
      <p>
        The original hybrid skipped{" "}
        {present(totals.original[index]).missing_bypassed} of the two missing
        offers and still flagged it for review. The simplified route asked Terra
        about both.
      </p>
      <p>
        Compare each uncertain note with the direct price from the same record.
        These are separate readings of two summaries. They do not show a live
        search.
      </p>
      <div className="evSteps">
        {outcomes
          .filter((o) => o.round === index + 1 && o.grade !== "correct")
          .map((o) => (
            <div key={o.id}>
              <b>{o.claim}</b>
              <p>{o.latest}</p>
              <p>
                Terra · {o.verdict} · {o.grade} · Reference · {o.expected}
              </p>
              {o.direct && (
                <p>
                  <b>Direct price</b> · {o.direct.latest} Terra returned{" "}
                  {o.direct.verdict}.
                </p>
              )}
            </div>
          ))}
      </div>
      <div className="evActions">
        <button onClick={() => setStudy("transfer")}>
          Inspect the merchant comparison
        </button>
      </div>
    </>
  );
}

export default function CalibrationLab({
  study,
  setStudy,
}: Recording & Controls) {
  const [index, setRound] = useState(0),
    [tab, choose] = useState("Shopper journeys");
  const round = present(study.rounds[index]);
  return (
    <section className="sourceReplay">
      <h2>When should Tess investigate before asking?</h2>
      <p>
        A missing detail matters only if it changes the answer. Compare the two
        travel cups. A care guide resolves one question immediately and makes
        the finish essential for the other.
      </p>
      <div className="quality-tabs" role="group" aria-label="Study">
        {["Shopper journeys", "Confidence", "Merchant uncertainty"].map(
          (name) => (
            <button
              key={name}
              aria-pressed={tab === name}
              onClick={() => choose(name)}
            >
              {name}
            </button>
          ),
        )}
      </div>
      <div className="quality-tabs" role="group" aria-label="Repetition">
        {study.rounds.map((_, i) => (
          <button
            key={i}
            aria-pressed={index === i}
            onClick={() => setRound(i)}
          >
            Round {i + 1}
          </button>
        ))}
      </div>
      {tab === "Shopper journeys" ? (
        <Journeys study={study} round={round} />
      ) : tab === "Confidence" ? (
        <Confidence round={round} />
      ) : (
        <Merchant study={study} index={index} setStudy={setStudy} />
      )}
      <div className="evActions">
        <button onClick={() => setStudy("discovery")}>
          See Tess choose merchant sources
        </button>
      </div>
      <details>
        <summary>Study scope and limits</summary>
        <p>
          Offline replay · {study.binding.model} · {study.binding.budget}{" "}
          fictional reads · {study.tokens.toLocaleString("en-GB")} tokens. Two
          passes over the same 16 scenarios and eight possible lookup results.
          The expected actions were authored before the run. Questions are
          example wording for the chosen category. No shopper was contacted.
        </p>
        <p>
          Merchant sufficiency labels were derived retrospectively from the
          earlier records. This separate study measured verdicts without numeric
          forecasts. Release stays on hold.
        </p>
        <p>
          {study.binding.version} · {study.recording}
        </p>
      </details>
    </section>
  );
}
