import { present } from "./features/lab/schema";
type Study = Recording["study"];
import { authority } from "./features/lab/authority";
import type { Recording } from "./features/lab/authority";
import type { Controls } from "./features/lab/viewer";
import React, { useEffect, useState } from "react";

const titles: Record<string, string> = {
  listing: "Roastworks · Listing",
  batch: "Roastworks · Current batch",
  online: "Royal Mail · Online tariff",
  rrp: "PlayStation · UK list price",
  "prior-rrp": "Earlier list price",
  "prior-deal": "Earlier promotion",
  "prior-online": "Earlier tariff",
  "prior-process": "Earlier process claim",
};
const verdicts: Record<string, string> = {
  review: "Request verification",
  hold: "Withhold",
  support: "Supported",
  contradict: "Contradicted",
};

function Source({
  url,
  children,
}: {
  url: string;
  children?: React.ReactNode;
}) {
  return (
    <a href={url} target="_blank" rel="noreferrer">
      {children} {new URL(url).hostname.replace(/^www\./, "")} ↗
    </a>
  );
}
function Checks({ records }: { records: Study["checks"] }) {
  return records.map((c) => (
    <div key={c.case + c.url + c.observed}>
      <Source url={c.url}>{titles[c.case]} ·</Source>
      <p>{c.note}</p>
    </div>
  ));
}

function Lesson({ memory, checks }: Pick<Study, "checks" | "memory">) {
  const current = present(memory.versions.at(-1)),
    pending = new Set(Object.values(memory.pending));
  return (
    <section className="evNotice sourceReplay">
      <div className="evMeta">
        {memory.state.replaceAll("_", " ")} · Inactive
      </div>
      <h2>Which source can answer this question?</h2>
      <p>{current.proposal.lesson}</p>
      <div className="evNext">
        <b>Why revisit this lesson?</b>
        <p>
          Separate checks touch {pending.size} cited cases. Royal Mail’s own
          tariff confirms the price, but Tess had only seen a summary linked to
          Scribd. Two more Roastworks pages still leave the batch unknown.
        </p>
        <details>
          <summary>Compare separate evidence with the draft</summary>
          <Checks records={checks.filter((c) => pending.has(c.case))} />
        </details>
      </div>
      <div className="evSteps">
        {memory.versions.map(({ proposal, id, changed }, i) => (
          <div key={id}>
            <div className="evMeta">
              Draft {i + 1} · {proposal.scope} scope proposed · {id.slice(0, 8)}
            </div>
            <b>
              {i === 0
                ? "From four earlier investigations"
                : "Revised after the web study"}
            </b>
            {i === 0 && <p>{proposal.lesson}</p>}
            <p>{proposal.boundary}</p>
            <details>
              <summary>Evidence and what could change this</summary>
              <p>{proposal.falsifier}</p>
              <p>
                Seen this round · {changed.map((k) => titles[k]).join(", ")}
              </p>
              <p>
                Cited by Tess ·{" "}
                {proposal.cases.map((k) => titles[k]).join(", ")}
              </p>
            </details>
          </div>
        ))}
      </div>
      <p>
        Terra proposed both drafts. The investigation never saw the lesson, but
        its instructions warned about repeated citations. A fictional comparison
        is available. Field validation is still needed. No project evidence or
        automatic activation.
      </p>
    </section>
  );
}

export function PatternReview({
  api,
  visit,
}: {
  api: Controls["api"];
  visit: Controls["setStudy"];
}) {
  const [study, setStudy] = useState<Study | null>(null),
    [error, fail] = useState("");
  useEffect(() => {
    let active = true;
    api("lab-recording", { study: "authority" })
      .then((r) => {
        if (active) setStudy(authority.parse(r).study);
      })
      .catch((e) => {
        if (active) fail(e.message);
      });
    return () => {
      active = false;
    };
  }, [api]);
  if (error) return <p role="alert">{error}</p>;
  if (!study) return <p role="status">Loading public lesson…</p>;
  return (
    <>
      <button className="evPrimary" onClick={() => visit("lessons")}>
        See how Tess chose and tested lessons
      </button>
      <Lesson {...study} />
      <div className="evActions">
        <button onClick={() => visit("authority")}>
          Inspect search decisions
        </button>
        <button onClick={() => visit("discovery")}>
          Inspect earlier investigations
        </button>
      </div>
    </>
  );
}

function Case({
  trial,
  checks,
}: {
  trial: Study["cases"][number];
  checks: Study["checks"];
}) {
  const { question, seed, steps, final, sources, signal, reports } = trial;
  return (
    <div className="evDetail">
      <div className="evMeta">
        {verdicts[final.action]} · {signal.pages} distinct{" "}
        {signal.pages === 1 ? "page" : "pages"}
      </div>
      <h2>{question.split("?")[0]}?</h2>
      <p>{final.finding}</p>
      <div className="evSteps">
        <div>
          <div className="evMeta">Starting record · {seed.date}</div>
          <b>{seed.title}</b>
          <p>{seed.text}</p>
          <Source url={seed.url}>Archive link ·</Source>
        </div>
        {reports.map((r, i) => (
          <div key={i}>
            <div className="evMeta">
              Search requested by Tess · {i + 1} of 1
            </div>
            <p>{present(steps[i]).finding}</p>
            <details>
              <summary>Query and hosted search summary</summary>
              <p>Study question · {question}</p>
              <p>
                <b>{present(steps[i]).query}</b>
              </p>
              <p>{r.display}</p>
              {r.links.map((link, j) => (
                <div key={j}>
                  <Source url={link.url}>
                    [w{i + 1}.{j + 1}]
                  </Source>
                </div>
              ))}
            </details>
          </div>
        ))}
        <div>
          <div className="evMeta">
            Source assessment · {signal.web_leads} web citations
          </div>
          {signal.repeated_page && (
            <p>
              <b>Every citation points to the original page.</b>
            </p>
          )}
          {reports.length > 0 && (
            <p>
              Tess rated relevance to the claim. She received a search summary
              and links, without the linked page text.
            </p>
          )}
          {final.assessments.map((a) => (
            <details key={a.source}>
              <summary>
                {a.source} · {a.role} ·{" "}
                {a.source === "archive" ? "Saved note" : "Indirect summary"} ·{" "}
                {new URL(present(sources[a.source])).hostname.replace(
                  /^www\./,
                  "",
                )}
              </summary>
              <p>{a.reason}</p>
              <Source url={present(sources[a.source])} />
            </details>
          ))}
        </div>
      </div>
      <div className="evNext">
        <b>Separate checks · outside Tess’s evidence</b>
        <Checks records={checks.filter((c) => c.case === trial.id)} />
      </div>
    </div>
  );
}

export default function AuthorityLab({
  study,
  setStudy,
}: Recording & Controls) {
  const [selected, choose] = useState("batch"),
    { usage, cases } = study;
  return (
    <section className="sourceReplay">
      <h1>Can a web search settle the conflict?</h1>
      <p>
        Compare what the seller wrote with what happened in production. Tess
        chose a query for each of three real-world questions. The fourth asked
        only about a saved page.
      </p>
      <button className="evBack" onClick={() => setStudy("patterns")}>
        Review Tess’s revised lesson →
      </button>
      <div className="evGrid">
        <div className="evChoices">
          {cases.map((t) => (
            <button
              key={t.id}
              aria-pressed={selected === t.id}
              onClick={() => choose(t.id)}
            >
              <strong>{titles[t.id]}</strong>
              <small>
                {verdicts[t.final.action]} ·{" "}
                {t.reports.length ? "1 search" : "Archive only"} ·{" "}
                {(t.ms / 1000).toFixed(1)} s
              </small>
            </button>
          ))}
        </div>
        <Case
          key={selected}
          trial={present(cases.find((t) => t.id === selected))}
          checks={study.checks}
        />
      </div>
      <details>
        <summary>Study limits and workload</summary>
        <p>
          {study.binding.model} · {study.started.slice(0, 10)} ·{" "}
          {usage.requests} requests including {usage.searches} hosted searches ·{" "}
          {usage.tokens.toLocaleString("en-GB")} tokens.
        </p>
        <p>
          {usage.failures} pilot decisions failed validation. The revised study
          constrained source IDs and allowed at most one search per real-world
          question. Search depth was capped. These cases cannot establish an
          optimal stopping policy.
        </p>
      </details>
      <div className="evActions">
        <button onClick={() => setStudy("discovery")}>
          Compare with the archive study
        </button>
        <button onClick={() => setStudy("patterns")}>
          Open pattern review
        </button>
      </div>
    </section>
  );
}
