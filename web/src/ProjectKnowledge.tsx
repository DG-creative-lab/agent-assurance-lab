import type {
  ReviewProps,
  Knowledge,
  Offer,
  Belief,
  Pattern,
  Edit,
  Prior,
  Mode,
  ReviewState,
  Change,
  Case,
} from "./features/knowledge/contracts";
type Context = { knowledge: Knowledge; state: ReviewState };
type EditorState = { mode: Mode; prior?: Prior };
import React, { useState } from "react";
import { emptyRef, initialEvidence } from "./beliefEvidence";
import KnowledgeDrafts from "./KnowledgeDrafts";
import "./knowledge.css";

const statuses: Record<string, string> = {
  proposed: "Proposed",
  disputed: "Counterevidence",
  recorded: "Recorded",
  expired: "Expired",
  narrowed: "Narrower evidence",
  needs_review: "Review needed",
  superseded: "Revised",
  replaced: "Source changed",
  unavailable: "Unavailable",
  answer_changed: "Answer corrected",
};
const heading = {
  offer: "Record offer",
  belief: "Record belief",
  pattern: "Propose pattern",
};
const label = (
  o: Pick<
    Offer,
    "brand" | "product" | "variant" | "seller" | "market" | "captured"
  >,
) =>
  [o.brand, o.product, o.variant, o.seller, o.market, o.captured].join(" · ");
const sortRecent = <T extends { revision: number }>(rows: Record<string, T>) =>
  Object.values(rows).sort((a, b) => b.revision - a.revision);

function OfferFields({ source, today }: { source?: Prior; today: string }) {
  return (
    <>
      <p>
        Record what the merchant page says. Use the same identifiers for the
        same product and seller. A new copy at this URL for this seller and
        market can replace earlier terms.
      </p>
      <div className="pair">
        {Object.entries({
          brand: "Brand",
          product: "Product",
          variant: "Variant ID or SKU",
          seller: "Seller",
          market: "Market",
          captured: "Captured",
          review_by: "Review by",
        }).map(([k, title]) => (
          <label key={k}>
            {title}
            <input
              name={k}
              required
              type={["review_by", "captured"].includes(k) ? "date" : "text"}
              min={k === "review_by" ? today : undefined}
              max={k === "captured" ? today : undefined}
              maxLength={180}
              defaultValue={
                k === "captured"
                  ? today
                  : (source?.[
                      k as "brand" | "product" | "variant" | "seller" | "market"
                    ] ?? (k === "market" ? "GB" : ""))
              }
            />
          </label>
        ))}
      </div>
      <label>
        Page URL
        <input
          name="source"
          required
          type="url"
          placeholder="https://"
          defaultValue={source?.source}
        />
      </label>
      <label>
        Exact merchant passage
        <textarea name="body" required defaultValue={source?.body} />
      </label>
    </>
  );
}

function Evidence({ offers, prior }: { offers: Offer[]; prior?: Prior }) {
  const [refs, set] = useState(() => initialEvidence(offers, prior?.facts));
  const update = (i: number, patch: Partial<ReturnType<typeof emptyRef>>) =>
    set(refs.map((v, j) => (i === j ? { ...v, ...patch } : v)));
  return (
    <>
      {refs.map(({ file, role, quote }, i) => {
        const o = offers.find((row) => row.file === file);
        return (
          <fieldset key={i}>
            <legend>Evidence {i + 1}</legend>
            <label>
              Offer
              <select
                name="file"
                required
                value={file}
                onChange={(e) => update(i, { file: e.target.value, quote: "" })}
              >
                <option value="">Choose a dated offer</option>
                {offers.map((row) => (
                  <option key={row.file} value={row.file}>
                    {label(row)} · {row.source}
                  </option>
                ))}
              </select>
            </label>
            {o && (
              <>
                <blockquote>{o.body}</blockquote>
                <button
                  type="button"
                  onClick={() => update(i, { quote: o.body.slice(0, 1500) })}
                >
                  {o.body.length > 1500
                    ? "Use first 1,500 characters"
                    : "Use full passage"}
                </button>
              </>
            )}
            <label>
              Exact quote
              <textarea
                required
                name="quote"
                maxLength={1500}
                value={quote}
                onChange={(e) => update(i, { quote: e.target.value })}
              />
            </label>
            <label>
              How does it affect this belief?
              <select
                name="role"
                value={role}
                onChange={(e) => update(i, { role: e.target.value })}
              >
                <option value="support">Supports</option>
                <option value="counter">Challenges</option>
              </select>
            </label>
            {refs.length > 1 && (
              <button
                type="button"
                onClick={() => set(refs.filter((_, j) => i !== j))}
              >
                Remove passage
              </button>
            )}
          </fieldset>
        );
      })}
      {refs.length < 8 && (
        <button type="button" onClick={() => set([...refs, emptyRef()])}>
          Add supporting or contrary evidence
        </button>
      )}
    </>
  );
}
function BeliefFields({
  knowledge,
  prior,
  state,
}: Context & { prior?: Prior }) {
  const cases = Object.entries(knowledge.missions);
  const [id, select] = useState(prior?.case || cases.at(-1)?.[0]);
  const mission = id ? knowledge.missions[id] : undefined;
  if (!mission) return <p role="alert">Original question unavailable.</p>;
  const offers = Object.values(knowledge.offers).filter(
    (o) => o.status === "current" && o.market === mission.market,
  );
  return (
    <>
      <label>
        Shopper question
        <select
          name="case"
          required
          value={id}
          onChange={(e) => select(e.target.value)}
        >
          {cases
            .filter(([key]) => !prior || prior.case === key)
            .map(([key, m]) => (
              <option key={key} value={key}>
                {m.question} · {m.market} · {m.surface} · {m.captured} ·{" "}
                {key.slice(0, 6)}
              </option>
            ))}
        </select>
      </label>
      <p>
        {mission.target} ·{" "}
        {mission.mention === null
          ? "Mention unchecked"
          : mission.mention
            ? "Mentioned"
            : "No mention"}{" "}
        · Consideration unknown
      </p>
      <blockquote>
        {
          state.artefacts.find(
            (a): a is Case => a.kind === "investigation" && a.id === id,
          )?.data.capture.answer
        }
      </blockquote>
      <p>
        Choose evidence for one product variant. Only current offers in{" "}
        {mission.market} are eligible. Linking an offer records your
        interpretation.
      </p>
      {!offers.length ? (
        <p role="alert">Record an offer for this market first.</p>
      ) : (
        <Evidence key={id} offers={offers} prior={prior} />
      )}
      <label>
        Decision or next action
        <textarea
          name="decision"
          required
          maxLength={700}
          defaultValue={prior?.decision}
        />
      </label>
    </>
  );
}

function Editor({
  mode,
  prior,
  knowledge,
  change,
  cancel,
  state,
}: Context & EditorState & { change: Change; cancel: () => void }) {
  const [error, fail] = useState(""),
    [busy, wait] = useState(false);
  async function save(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    const form = new FormData(e.currentTarget);
    let action: Parameters<Change>[0] = "save-offer",
      payload: Record<string, unknown> = Object.fromEntries(form.entries());
    if (mode !== "offer") {
      payload = {
        previous: prior?.id ?? null,
        statement: form.get("statement"),
        challenge: form.get("challenge"),
      };
      if (mode === "belief") {
        action = "save-belief";
        if (prior?.fromDraft) payload.draft = prior.fromDraft;
        Object.assign(payload, {
          case: form.get("case"),
          decision: form.get("decision"),
          evidence: form.getAll("file").map((file, i) => ({
            file,
            quote: form.getAll("quote")[i],
            role: form.getAll("role")[i],
          })),
        });
      } else {
        action = "propose-pattern";
        payload.beliefs = form.getAll("belief");
      }
    }
    wait(true);
    try {
      await change(action, payload);
      cancel();
    } catch (err) {
      fail(err instanceof Error ? err.message : "Unable to save.");
      wait(false);
    }
  }
  return (
    <form className="kbEditor" onSubmit={save}>
      <h2>{prior && !prior.draft ? "Revise record" : heading[mode]}</h2>
      {mode === "offer" ? (
        <OfferFields source={prior} today={knowledge.as_of} />
      ) : (
        <>
          <label>
            {mode === "belief"
              ? "What do you believe?"
              : "What repeats across these cases?"}
            <textarea
              required
              name="statement"
              maxLength={1000}
              defaultValue={prior?.statement}
            />
          </label>
          {mode === "belief" ? (
            <BeliefFields {...{ knowledge, prior, state }} />
          ) : (
            <>
              <p>
                Select current beliefs from at least two cases. Check for shared
                sources. This proposal stays inside the project.
              </p>
              {sortRecent(knowledge.beliefs)
                .filter((b) => b.status === "recorded")
                .map((b) => (
                  <label key={b.id} className="kbChoice">
                    <input
                      type="checkbox"
                      name="belief"
                      value={b.id}
                      defaultChecked={prior?.beliefs?.some(
                        (r) => r.id === b.id,
                      )}
                    />
                    <span>
                      {b.statement}
                      <small>
                        {b.mission.question} · Revision {b.revision}
                      </small>
                    </span>
                  </label>
                ))}
            </>
          )}
          <label>
            What would change your mind?
            <textarea
              required
              name="challenge"
              maxLength={700}
              defaultValue={prior?.challenge}
            />
          </label>
        </>
      )}
      {error && <p role="alert">{error}</p>}
      <div className="evActions">
        <button className="evPrimary" disabled={busy}>
          Save {mode}
        </button>
        <button type="button" disabled={busy} onClick={cancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}

function Trace({
  item,
  knowledge,
  state,
  edit,
}: Context & { item: Belief | Pattern; edit: Edit | null }) {
  const belief = "mission" in item;
  const offerLabel = (id: string) => {
    const offer = knowledge.offers[id];
    return offer ? label(offer) : file(id)?.name;
  };
  const file = (id: string) => state.files.find((f) => f.id === id);
  const prior =
    item.previous &&
    (knowledge.beliefs[item.previous] || knowledge.patterns[item.previous]);
  return (
    <article className="kbEntry">
      <div className="evMeta">
        {belief ? "Belief" : "Project pattern"} · {statuses[item.status]} ·
        Revision {item.revision}
      </div>
      <h3>{item.statement}</h3>
      {belief && item.draft && (
        <p>
          Based on a reviewed Tess draft from revision{" "}
          {knowledge.drafts[item.draft]?.revision ?? "unavailable"}.
        </p>
      )}
      {belief ? (
        <p>{item.decision}</p>
      ) : (
        <p>
          {item.beliefs.length} cases · {item.pages} distinct supporting{" "}
          {item.pages === 1 ? "page" : "pages"}
          {item.shared > 0
            ? " · Cases share a page. Check independence before generalising."
            : ""}
        </p>
      )}
      {item.issues.map((issue, i) => (
        <div key={i} className="evNext">
          <b>{statuses[issue.reason]}</b>
          {issue.belief && (
            <p>
              {knowledge.beliefs[issue.belief]?.statement ??
                "Belief unavailable"}
            </p>
          )}
          {issue.file && <p>{offerLabel(issue.file)}</p>}
          {issue.replacement && (
            <details>
              <summary>Inspect replacement</summary>
              <pre>{file(issue.replacement)?.text}</pre>
            </details>
          )}
        </div>
      ))}
      {belief && item.status === "narrowed" && (
        <p>
          Remaining support ·{" "}
          {item.facts
            .filter(
              (f) => f.role === "support" && item.remaining.includes(f.offer),
            )
            .map(label)
            .join(", ")}
        </p>
      )}
      <details>
        <summary>
          {belief ? "Replay original decision" : "Inspect supporting beliefs"}
        </summary>
        <p>
          {item.actor} · {new Date(item.recorded).toLocaleString()} ·{" "}
          {statuses[item.initial]}
        </p>
        {belief ? (
          <>
            <p>
              <b>{item.mission.question}</b>
            </p>
            <p>
              {item.mission.surface} · {item.mission.origin} ·{" "}
              {item.mission.market} · {item.mission.captured}
            </p>
            <blockquote>
              {
                state.artefacts.find(
                  (a): a is Case =>
                    a.kind === "investigation" && a.id === item.case,
                )?.data.capture.answer
              }
            </blockquote>
            <p>
              {item.mission.target} ·{" "}
              {item.mission.mention === null
                ? "Mention unchecked"
                : item.mission.mention
                  ? "Mentioned"
                  : "No mention"}{" "}
              · Consideration unknown
            </p>
            {item.facts.map((f, i) => (
              <div key={i}>
                <b>
                  {f.role === "support" ? "Supports" : "Challenges"} ·{" "}
                  {label(f)}
                </b>
                <blockquote>{f.quote}</blockquote>
                <p>
                  {f.cited ? "Cited page" : "Additional source"} ·{" "}
                  {f.same_day ? "Same capture day" : "Different capture dates"}{" "}
                  · Review by {f.review_by}
                </p>
                {knowledge.offers[f.file]?.revision === f.revision ? (
                  <details>
                    <summary>Original source · {f.file.slice(0, 8)}</summary>
                    <pre>{file(f.file)?.text}</pre>
                  </details>
                ) : (
                  <p>Original file revision unavailable.</p>
                )}
              </div>
            ))}
          </>
        ) : (
          item.beliefs.map((ref) => {
            const b = knowledge.beliefs[ref.id];
            if (!b) return <p key={ref.id}>Original belief unavailable.</p>;
            return (
              <p key={ref.id}>
                <b>
                  Revision {b.revision} · {b.statement}
                </b>
                <br />
                {b.mission.question}
              </p>
            );
          })
        )}
        <p>
          <b>What could overturn it</b>
          <br />
          {item.challenge}
        </p>
        {prior && (
          <p>
            Revises project revision {prior.revision} · {prior.statement}
          </p>
        )}
      </details>
      {edit &&
        !item.successor &&
        (!belief || knowledge.missions[item.case]) && (
          <button
            className="evBack"
            onClick={() => edit(belief ? "belief" : "pattern", item)}
          >
            Revise {belief ? "belief" : "pattern"}
          </button>
        )}
    </article>
  );
}

export default function ProjectKnowledge({
  log,
  actions,
  change,
  state,
  record,
}: ReviewProps) {
  const [editor, setEditor] = useState<EditorState | null>(null);
  const knowledge = log.knowledge;
  const offers = Object.values(knowledge.offers).filter(
    (o) => o.status === "current",
  );
  const beliefs = sortRecent(knowledge.beliefs);
  const items = sortRecent({ ...knowledge.beliefs, ...knowledge.patterns });
  const canWrite = actions.includes("write-knowledge");
  const edit: Edit = (mode, prior) => setEditor({ mode, prior });
  const ready =
    new Set(beliefs.filter((b) => b.status === "recorded").map((b) => b.case))
      .size >= 2;
  const cases = Object.keys(knowledge.missions).length;
  return (
    <section className="kb">
      <div className="evMeta">Project only · {knowledge.as_of}</div>
      <h2>Commercial evidence</h2>
      <p>
        Answers · {cases} / Current offers · {offers.length} / Beliefs and
        patterns · {items.filter((i) => !i.successor).length}
      </p>
      {editor ? (
        <Editor
          {...editor}
          {...{ knowledge, change, state }}
          cancel={() => setEditor(null)}
        />
      ) : (
        <>
          {canWrite && (
            <div className="evActions">
              {actions.includes("record") && (
                <button onClick={record}>Record answer</button>
              )}
              {actions.includes("record") && (
                <button className="evPrimary" onClick={() => edit("offer")}>
                  Record offer
                </button>
              )}
              {cases > 0 && offers.length > 0 && (
                <button onClick={() => edit("belief")}>Record belief</button>
              )}
              {ready && (
                <button onClick={() => edit("pattern")}>Propose pattern</button>
              )}
            </div>
          )}
          <KnowledgeDrafts
            {...{ knowledge, state, change }}
            edit={canWrite ? edit : null}
          />
          {!items.length && (
            <p>
              Link a saved answer to an exact merchant passage to record your
              decision. Compare beliefs from two cases to propose a pattern.
              Proposals stay inactive.
            </p>
          )}
          <details>
            <summary>Current offers · {offers.length}</summary>
            {offers.map((o) => (
              <div key={o.file}>
                <b>{label(o)}</b>
                <p>{o.source}</p>
                <blockquote>{o.body}</blockquote>
                {canWrite && actions.includes("record") && (
                  <button className="evBack" onClick={() => edit("offer", o)}>
                    Save new copy
                  </button>
                )}
              </div>
            ))}
          </details>
          {items.map((item) => (
            <Trace
              key={item.id}
              {...{ item, knowledge, state }}
              edit={canWrite ? edit : null}
            />
          ))}
        </>
      )}
    </section>
  );
}
