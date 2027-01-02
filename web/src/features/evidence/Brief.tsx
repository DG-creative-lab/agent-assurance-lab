import type { Report, ReviewProps } from "./contracts";
import type { ReactNode } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ChevronLeft,
  CircleAlert,
  CircleDashed,
  CircleCheck,
  Database,
  Globe2,
  Link2,
  MessageSquareText,
  Plus,
  Search,
  ShoppingBag,
} from "lucide-react";
import { money, date, siteLabel, state, id, save } from "../../shared/format";
import { provenance } from "../../observationHistory";
import { exportChecks } from "../../Acquisition";
import { Answer } from "../../Probes";
import { ReviewClaim } from "../../Quality";
const isPublished = (c: Report["capture"]) => c.source.startsWith("Published");
const gap = (r: Report) => r.delta != null && Number(r.delta) !== 0;
function headline(r: Report) {
  if (!r.offer_priority && gap(r) && r.fit !== false && r.handoff !== false)
    return (
      "The store price was " +
      money(Math.abs(Number(r.delta)), r.comparison.currency) +
      (Number(r.delta) > 0 ? " higher." : " lower.")
    );
  return r.title + ".";
}
export function exportBrief(r: Report) {
  const c = r.capture,
    m = r.comparison;
  save(
    "investigation.txt",
    "text/plain",
    [
      "ASSURANCE LAB    /    COMMERCE INVESTIGATION",
      m.target,
      headline(r),
      "",
      c.surface +
        " · " +
        c.source +
        " · " +
        c.market +
        " · " +
        c.captured +
        (isPublished(c) ? " (publication date, summary only)" : ""),
      provenance(r.acquisition, r.corrected),
      ...(r.acquisition
        ? [
            "Attempt " + r.acquisition.id,
            "Assignment " + r.acquisition.assignment,
          ]
        : []),
      ...[c.model, c.reference, c.context, r.retestNote].filter(Boolean),
      ...c.citations,
      "",
      "Question",
      c.question,
      "",
      "Answer",
      r.quality?.clean ?? c.answer,
      ...(r.quality?.clean != null ? ["Original Google text", c.answer] : []),
      "",
      ...Object.entries(m)
        .filter(([, v]) => v)
        .map(([k, v]) => k.replaceAll("_", " ") + "    " + v),
      "",
      ...(r.offer
        ? [
            "Shopify Storefront · supplied snapshot",
            r.offer.store + " · " + r.offer.retrieved + " · " + r.offer.country,
            r.offer.title +
              " · " +
              r.offer.handle +
              " · " +
              r.offer.variant_id +
              " · SKU " +
              r.offer.sku,
            money(r.offer.price, r.offer.currency) +
              " · " +
              (r.offer.available ? "Available" : "Unavailable"),
            JSON.stringify(r.offer.options),
            "Recorded needs    " +
              state(
                r.offer_check?.meets,
                "Passes recorded checks",
                "Fails a recorded check",
              ),
            "Same capture date    " + (r.offer_check?.same_day ? "Yes" : "No"),
          ]
        : []),
      "Shopper feedback    " + (m.feedback || "Unknown"),
      "Target mention    " +
        state(r.mention, "Present", "Absent from supplied text"),
      "Requirement wording    " + state(r.fit, "Matches", "Differs"),
      "Variant identifiers    " + state(r.handoff, "Match", "Differ"),
      "Hidden candidates, cause and purchase are unknown. Inputs are not independently verified.",
      "",
      r.alternative,
      "Suggested owner    " + r.owner,
      "Retest",
      r.retest,
      r.stop,
      ...(r.reviews || []).flatMap((v) => [
        "Analyst review · " + v.verdict + " · " + v.recorded + " · " + v.actor,
        "Claim · " + v.claim,
        "Passage · " + v.quote,
        "Source · " + v.source,
        "Product · " + v.product + " · Review by " + v.review_by,
      ]),
      ...exportChecks(r.receipts),
    ].join("\n"),
  );
}
export function Evidence({
  r,
  children,
  files,
  change,
  api,
  revision,
}: Omit<ReviewProps, "report"> & { r: Report; children: ReactNode }) {
  const c = r.capture,
    m = r.comparison,
    pub = isPublished(c);
  return (
    <>
      <div className="kicker">
        <Globe2 /> {c.surface} <i /> {c.market}
      </div>
      <h1>{m.target}</h1>
      <div className="metadata">
        {c.source} <span>·</span> {date(c.captured)}
      </div>
      <p>{provenance(r.acquisition, r.corrected)}</p>
      {r.retestNote && <p className="retest-note">{r.retestNote}</p>}
      <div className="timeline">
        <section>
          <b className="dot">
            <Search />
          </b>
          <h3>
            {r.acquisition?.origin === "shopper"
              ? "Shopper request"
              : "Recorded question"}
          </h3>
          <p>{c.question}</p>
        </section>
        <section>
          <b className="dot">
            <MessageSquareText />
          </b>
          <h3>{pub ? "Reported answer" : "Captured answer"}</h3>
          <Answer report={r} />
          {r.quality?.clean != null && (
            <details>
              <summary>Original Google text</summary>
              <p className="original-answer">{c.answer}</p>
            </details>
          )}
          {(c.model || c.reference) && (
            <small>
              {[c.model, c.reference, c.context].filter(Boolean).join(" · ")}
            </small>
          )}
          {c.citations.map((link, i) =>
            !r.quality || r.quality.sources[i]?.kind === "candidate" ? (
              <a href={link} key={link} target="_blank" rel="noreferrer">
                <Link2 />
                {pub ? "Read the Which? test" : siteLabel(link)}
                <ArrowUpRight />
              </a>
            ) : null,
          )}
          {r.quality?.sources.some((s) => s.kind !== "candidate") && (
            <details>
              <summary>Links set aside</summary>
              {r.quality.sources.map((s, i) =>
                s.kind === "candidate" ? null : (
                  <p key={i} className="original-answer">
                    {s.kind === "navigation" ? "Search link" : "Test host"} ·{" "}
                    {c.citations[i]}
                  </p>
                ),
              )}
            </details>
          )}
          {r.quality && (
            <ReviewClaim
              key={r.key}
              report={r}
              files={files}
              change={change}
              api={api}
              revision={revision}
            />
          )}
        </section>
        <section>
          <b className="dot">
            <ShoppingBag />
          </b>
          <h3>Storefront</h3>
          <p>
            {pub
              ? "Which? reported a price of £999 on the Microsoft Store page."
              : m.landed
                ? "Recorded price " +
                  money(m.landed, m.currency) +
                  (m.landing_date ? " on " + date(m.landing_date) : "") +
                  "."
                : "No landing price supplied."}{" "}
            {!pub && m.seller && "Seller · " + m.seller + ". "}
            {m.selected_sku
              ? "Selected SKU " + m.selected_sku + "."
              : "The selected SKU is unknown."}
          </p>
          {m.destination && (
            <a href={m.destination} target="_blank" rel="noreferrer">
              <Link2 />
              Open destination
              <ArrowUpRight />
            </a>
          )}
        </section>
        {r.offer && (
          <section>
            <b className="dot">
              <Database />
            </b>
            <h3>Shopify catalogue</h3>
            <p>
              {r.offer.title} · {r.offer.sku} ·{" "}
              {money(r.offer.price, r.offer.currency)} ·{" "}
              {r.offer.available ? "Available" : "Unavailable"}
            </p>
            <p>
              {Object.entries(r.offer.options)
                .map(([k, v]) => k + " · " + v)
                .join(" / ")}
            </p>
            {m.option && (
              <p>
                {m.option} · {m.required} ·{" "}
                {state(r.offer_check?.option, "Matches", "Differs")}
              </p>
            )}
            {m.ceiling && (
              <p>
                Item budget · {money(m.ceiling, m.currency)} ·{" "}
                {state(r.offer_check?.budget, "Within budget", "Over budget")}
              </p>
            )}
            <small>
              {r.offer.store} · {r.offer.country} · Variant {r.offer.variant_id}{" "}
              · {r.offer.retrieved}
            </small>
            <small>
              Supplied listing. The selection at the destination needs its own
              observation.
            </small>
          </section>
        )}
      </div>
      {children}
      <div className="note">
        <BookOpen />
        <span>
          {pub
            ? "This summary comes from a published test. The original session and listing were not independently captured."
            : r.acquisition?.probe
              ? c.surface === "OpenAI Responses API"
                ? "API research probe. This result cannot establish what a shopper saw in ChatGPT."
                : "SerpApi research probe. The captured text may omit product cards, tables and other Google interface elements."
              : c.source === "SerpApi export"
                ? "Extracted headings and snippets only. Tables and other content may be missing. This export is unverified."
                : "Imported evidence is unverified. Hidden candidates and purchase outcomes are unknown."}
        </span>
      </div>
    </>
  );
}
function CheckRow({
  name,
  status,
  yes,
  no,
}: {
  name: string;
  status?: boolean | null;
  yes: string;
  no: string;
}) {
  const Icon =
    status == null ? CircleDashed : status ? CircleCheck : CircleAlert;
  return (
    <div className="check">
      <span>{name}</span>
      <strong className={status == null ? "muted" : status ? "good" : "warn"}>
        <Icon />
        {state(status, yes, no)}
      </strong>
    </div>
  );
}
export function Brief({
  r,
  retest,
  planning,
}: {
  r: Report;
  retest?: () => void;
  planning: boolean;
}) {
  const m = r.comparison,
    diff =
      r.offer_check?.meets === false ||
      m.feedback === "unsatisfied" ||
      gap(r) ||
      r.handoff === false ||
      r.fit === false;
  return (
    <div className="paper">
      <div className={"flag " + (diff ? "warn" : "muted")}>
        <CircleAlert />
        {diff ? "Needs review" : "Evidence review"}
      </div>
      <h2>{headline(r)}</h2>
      {r.delta != null && (
        <div className="prices">
          <div>
            <small>Quoted price</small>
            <strong>{money(m.quoted, m.currency)}</strong>
          </div>
          <ArrowRight />
          <div>
            <small>Store price</small>
            <strong>{money(m.landed, m.currency)}</strong>
          </div>
        </div>
      )}
      <p>{r.alternative}</p>
      <div className="checks">
        {r.offer && (
          <CheckRow
            name="Recorded needs"
            status={r.offer_check?.meets}
            yes="Checks pass"
            no="Check failed"
          />
        )}
        <CheckRow
          name="Product mention"
          status={r.mention}
          yes="Found"
          no="Not found"
        />
        <CheckRow
          name="Requirement wording"
          status={r.fit}
          yes="Matches"
          no="Differs"
        />
        <CheckRow
          name="Variant match"
          status={r.handoff}
          yes="Matches"
          no="Differs"
        />
        <CheckRow
          name="Price match"
          status={r.delta == null ? null : !gap(r)}
          yes="Matches"
          no="Differs"
        />
        <div className="check">
          <span>Shopper feedback</span>
          <strong>{m.feedback || "Unknown"}</strong>
        </div>
      </div>
      <small className="caveat">
        Checks use supplied text and values. Candidate selection and purchase
        remain unknown.
      </small>
      <div className="owner">
        <div className="tag">Suggested owner</div>
        <strong>{r.owner}</strong>
      </div>
      <button
        className="primary"
        disabled={r.corrected || !retest}
        onClick={retest}
      >
        {planning ? "Back to evidence" : "Plan a retest"} <ArrowRight />
      </button>
    </div>
  );
}
export function Retest({
  r,
  back,
  start,
}: {
  r: Report;
  back: () => void;
  start: () => void;
}) {
  return (
    <>
      <button className="bare" onClick={back}>
        <ChevronLeft /> Evidence
      </button>
      <h1>Retest plan</h1>
      <p>{r.retest}</p>
      <div className="task">
        <h3>01　Match the request</h3>
        <p>
          {r.capture.surface} · {r.capture.market}
        </p>
        <p>{r.capture.question}</p>
      </div>
      <div className="task">
        <h3>02　Check the destination</h3>
        <p>
          Save the link, seller, SKU and price. Capture both screens before the
          listing changes.
        </p>
      </div>
      <div className="task">
        <h3>03　Review the outcome</h3>
        <p>{r.stop}</p>
      </div>
      <button className="accent" onClick={start}>
        <Plus /> Record a new observation
      </button>
    </>
  );
}
export function addNote(r: Report, previous: Report, selected: number) {
  const a = previous.capture,
    b = r.capture,
    x = previous.comparison,
    y = r.comparison;
  const common =
    !previous.corrected &&
    !r.corrected &&
    r.acquisition?.origin === previous.acquisition?.origin &&
    r.acquisition?.session === previous.acquisition?.session &&
    r.acquisition?.locale === previous.acquisition?.locale &&
    a.question === b.question &&
    a.market === b.market &&
    (isPublished(a) || a.source === b.source) &&
    x.expected_sku === y.expected_sku &&
    x.expected_variant === y.expected_variant &&
    x.seller === y.seller &&
    a.surface === b.surface &&
    x.currency === y.currency &&
    x.target === y.target &&
    x.option === y.option &&
    x.ceiling === y.ceiling &&
    previous.offer?.variant_id === r.offer?.variant_id &&
    previous.offer?.country === r.offer?.country &&
    x.required === y.required &&
    a.context === b.context &&
    a.model === b.model;
  const needs = (entry: Report) =>
    state(entry.offer_check?.meets, "pass", "fail");
  const changes =
    (r.offer && previous.offer
      ? " Recorded checks " + needs(previous) + " → " + needs(r) + "."
      : "") +
    (previous.delta != null && r.delta != null
      ? " Absolute price gap " +
        money(Math.abs(+previous.delta), x.currency) +
        " → " +
        money(Math.abs(Number(r.delta)), y.currency) +
        "."
      : "");
  r.retestNote =
    "Follow-up to case " +
    id(selected) +
    ". " +
    y.change +
    " · " +
    (!common
      ? "Inputs changed. Review separately."
      : isPublished(a)
        ? "Published baseline only. The original session settings are unavailable." +
          changes
        : "Same recorded request, market and target." +
          changes +
          " Confirm seller, variant and timing before closing.");
}
