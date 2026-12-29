import { ReviewClaim } from "./Quality";
import { ProbeDialog, ProbeHistory, Answer } from "./Probes";
import {
  NextObservation,
  CollectionReceipts,
  exportChecks,
} from "./Acquisition";
import { Acquisition, ObservationHistory, Permission } from "./Observations";
import { coverage, provenance } from "./observations.mjs";
import Learning from "./Learning";
import ValidationLab from "./ValidationLab";
import MerchantLab from "./MerchantLab";
import ReaderLab from "./ReaderLab";
import SkillLab from "./SkillLab";
import CycleLab from "./CycleLab";
import CompletenessLab from "./CompletenessLab";
import RepeatLab from "./RepeatLab";
import ChallengeLab from "./ChallengeLab";
import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowDown,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ChevronLeft,
  CircleAlert,
  CircleCheck,
  CircleDashed,
  FolderOpen,
  FolderPlus,
  Database,
  Download,
  FileText,
  FlaskConical,
  Globe2,
  Shapes,
  Link2,
  Menu,
  MessageSquareText,
  Monitor,
  Plus,
  Search,
  ShoppingBag,
  Upload,
  Workflow,
  X,
} from "lucide-react";
import "./style.css";
import { ProjectView, EditDialog } from "./Project";
import Routing from "./Routing";
import Planner from "./Planner";
import MemoryLab from "./MemoryLab";
import RetrievalLab from "./RetrievalLab";
import Consideration from "./Consideration";
import { useIdentity, BrandStudio, Tess } from "./Identity";
import { useConnection } from "./Connection";
import "./identity.css";

async function request(route, body = {}, headers = {}) {
  const r = await fetch("/api/" + route, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw Error(data.error);
  return data;
}
const money = (value, currency) =>
  new Intl.NumberFormat("en-GB", { style: "currency", currency }).format(
    Number(value),
  );
const date = (value) =>
  new Date(value + "T12:00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
function siteLabel(url) {
  try {
    return new URL(url).hostname;
  } catch {
    return "Source link";
  }
}
const state = (v, yes, no) => (v == null ? "Unknown" : v ? yes : no);
const surfaces = [
  "ChatGPT",
  "OpenAI Dots",
  "Meta Muse",
  "Google AI Overview",
  "Google AI Mode",
  "Grok",
  "Perplexity",
  "Other",
];
const id = (n) => String(n + 1).padStart(2, "0");
function save(name, type, text) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 500);
}
const isPublished = (c) => c.source.startsWith("Published");
const gap = (r) => r.delta != null && Number(r.delta) !== 0;
function headline(r) {
  if (!r.offer_priority && gap(r) && r.fit !== false && r.handoff !== false)
    return (
      "The store price was " +
      money(Math.abs(+r.delta), r.comparison.currency) +
      (Number(r.delta) > 0 ? " higher." : " lower.")
    );
  return r.title + ".";
}
function exportBrief(r) {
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
                r.offer_check.meets,
                "Passes recorded checks",
                "Fails a recorded check",
              ),
            "Same capture date    " + (r.offer_check.same_day ? "Yes" : "No"),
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
function Evidence({ r, children, files, change, api, revision }) {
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
            !r.quality || r.quality.sources[i].kind === "candidate" ? (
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
                {state(r.offer_check.option, "Matches", "Differs")}
              </p>
            )}
            {m.ceiling && (
              <p>
                Item budget · {money(m.ceiling, m.currency)} ·{" "}
                {state(r.offer_check.budget, "Within budget", "Over budget")}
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
function CheckRow({ name, status, yes, no }) {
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
function Brief({ r, retest, planning }) {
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
            status={r.offer_check.meets}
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
      <button className="primary" disabled={r.corrected} onClick={retest}>
        {planning ? "Back to evidence" : "Plan a retest"} <ArrowRight />
      </button>
    </div>
  );
}
function Retest({ r, back, start }) {
  const m = r.comparison;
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
const fileData = async (file) => {
  if (!file || file.size > 1900000)
    throw Error("Choose a JSON export under 1.9 MB.");
  try {
    return JSON.parse(await file.text());
  } catch {
    throw Error("Choose a valid JSON export.");
  }
};
function Field({ name, label, area = false, value = "", ...props }) {
  const Tag = area ? "textarea" : "input";
  return (
    <label>
      {label}
      <Tag name={name} defaultValue={value} {...props} />
    </label>
  );
}
function Import({ close, add, initial, retest, proposed, event, retry }) {
  const [attempt] = useState(() => crypto.randomUUID()),
    [status, result] = useState(event && !retry ? event.status : "observed"),
    [origin, classify] = useState(
      event?.origin ||
        (proposed || initial !== "manual" ? "research_probe" : "unknown"),
    );
  const missing = status !== "observed";
  const [kind, setKind] = useState(initial),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const ref = useRef();
  const c = event || retest?.capture || proposed?.capture || {},
    m = retest?.comparison || proposed?.comparison || {};
  useEffect(() => {
    ref.current.showModal();
  }, []);
  const manual = kind === "manual";
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const form = new FormData(e.currentTarget),
      get = (k) => String(form.get(k) || "").trim();
    const collect = (keys) =>
      Object.fromEntries(keys.split(" ").map((k) => [k, get(k)]));
    try {
      const acquisition = {
        status,
        origin,
        permission: get("permission") || "unknown",
        ...(manual || missing || (event && !retry)
          ? { id: get("attempt") }
          : {}),
        ...(event ? { [retry ? "retry_of" : "correction_of"]: event.id } : {}),
        ...(!retry
          ? {
              ...collect(
                "frame inclusion_rule prompt_family limitations locale session",
              ),
              repetition: Number(get("repetition") || 1),
            }
          : {}),
      };
      if (missing) {
        await add({
          kind: "manual",
          acquisition: { ...acquisition, reason: get("reason") },
          capture: collect("surface market captured question"),
        });
        return;
      }
      if (form.get("shopify")?.size)
        acquisition.merchant_permission =
          get("merchant_permission") || "unknown";
      await add({
        kind,
        acquisition,
        shopify: form.get("shopify")?.size
          ? await fileData(form.get("shopify"))
          : null,
        data: manual ? null : await fileData(form.get("file")),
        capture: collect("surface market captured question answer link"),
        comparison: collect(
          "target required offered expected_sku expected_variant selected_sku currency quoted landed destination landing_date seller option ceiling feedback change",
        ),
      });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }
  return (
    <dialog ref={ref} onCancel={close} aria-label="Investigation form">
      <form onSubmit={submit}>
        <header>
          <h3>{retest ? "Record a retest" : "Record observation"}</h3>
          <button type="button" aria-label="Close" onClick={close}>
            <X />
          </button>
        </header>
        <div className="body">
          <p>
            Captured answers create a brief. Missing results stay in Sources.
            Use only public or sanitised observations. Never include tokens,
            private chats or customer details.
          </p>
          {proposed && (
            <p>
              Draft question from {proposed.method}. Verify the exact request
              and provide an answer you actually observed. The draft is not
              evidence.
            </p>
          )}
          <Acquisition
            {...{
              event,
              retry,
              manual: manual || missing,
              status,
              result,
              origin,
              classify,
              attempt,
            }}
          />
          {missing ? (
            <>
              <Field
                name="surface"
                label="Surface"
                value={c.surface}
                placeholder="ChatGPT"
                required
              />
              <div className="pair">
                <Field name="market" label="Market" value={c.market} required />
                <Field
                  name="captured"
                  label="Attempt date"
                  type="date"
                  required
                />
              </div>
              <Field
                name="question"
                label="Question"
                area
                value={c.question}
                required
              />
              <Field
                name="reason"
                label="Why was there no answer?"
                area
                required
                maxLength={500}
              />
            </>
          ) : (
            <>
              <label>
                Evidence source
                <select
                  value={kind}
                  disabled={
                    (!!event && !retry) || (retry && origin === "shopper")
                  }
                  onChange={(e) => {
                    setKind(e.target.value);
                    if (e.target.value !== "manual" && !retry)
                      classify("research_probe");
                  }}
                >
                  <option value="manual">Manual capture</option>
                  <option value="serpapi">
                    SerpApi · AI Overview or AI Mode
                  </option>
                  <option value="profound">Profound · Tracked answer</option>
                  <option value="responses">OpenAI · Responses API</option>
                </select>
              </label>
              {manual ? (
                <div className="pair">
                  <label>
                    Surface
                    <select name="surface" defaultValue={c.surface}>
                      {surfaces.map((s) => (
                        <option key={s}>{s}</option>
                      ))}
                    </select>
                  </label>
                  <Field
                    name="captured"
                    label="Capture date"
                    required
                    type="date"
                  />
                </div>
              ) : (
                <Field
                  name="file"
                  label={
                    kind === "profound"
                      ? "Answer JSON · one run from /v2/prompts/answers"
                      : "Provider JSON export"
                  }
                  type="file"
                  accept=".json,application/json"
                  required
                />
              )}
              <div className="pair">
                <Field
                  name="target"
                  label="Target product or brand"
                  placeholder="Surface Pro"
                  value={m.target}
                  required
                />
                {kind !== "profound" && (
                  <Field
                    name="market"
                    label="Market"
                    placeholder="UK"
                    value={c.market}
                    required
                  />
                )}
              </div>
              {kind !== "profound" && (
                <Field
                  name="question"
                  label={
                    kind === "serpapi"
                      ? "Query if missing from file"
                      : "Original question"
                  }
                  value={c.question}
                  required={kind !== "serpapi"}
                  area
                />
              )}
              {manual && (
                <>
                  <Field name="answer" label="Visible answer" area required />
                  <Field
                    name="link"
                    type="url"
                    label="Public source link (optional)"
                    placeholder="https://…"
                  />
                </>
              )}
              {retest && (
                <Field
                  name="change"
                  label="What did you change or repeat?"
                  placeholder="One change, or a repeat with no changes"
                  required
                />
              )}
              <h3>Compare evidence</h3>
              <p>
                Optional. Leave missing facts blank. Use the same currency and
                seller.
              </p>
              <div className="pair">
                <Field
                  name="required"
                  label="Requirement in request"
                  value={m.required}
                  placeholder="12-inch"
                />
                <Field
                  name="offered"
                  label="Wording in answer"
                  placeholder="12-inch"
                />
              </div>
              <div className="pair">
                <Field
                  name="expected_sku"
                  label="Intended SKU"
                  value={m.expected_sku}
                />
                <Field name="selected_sku" label="Selected SKU" />
              </div>
              <div className="pair amounts">
                <label>
                  Currency
                  <select name="currency" defaultValue={m.currency}>
                    {["GBP", "USD", "EUR"].map((v) => (
                      <option key={v}>{v}</option>
                    ))}
                  </select>
                </label>
                <Field
                  name="quoted"
                  label="Quoted price"
                  placeholder="19.99"
                  inputMode="decimal"
                />
                <Field name="landed" label="Store price" inputMode="decimal" />
              </div>
              <div className="pair">
                <Field name="seller" label="Seller" />
                <Field name="destination" type="url" label="Store URL" />
                <Field
                  name="landing_date"
                  type="date"
                  label="Store visit date"
                />
              </div>
              <details open={!!retest?.offer}>
                <summary>Check the shopper’s needs against Shopify</summary>
                <p>
                  Use the local connector’s variant file. Match the intended
                  SKU, market and currency. Enter the myshopify.com domain as
                  seller. Check the option value against the request.
                </p>
                <Field
                  name="shopify"
                  type="file"
                  accept=".json,application/json"
                  label="Shopify variant JSON"
                />
                <Field
                  name="expected_variant"
                  label="Intended variant ID (if known independently)"
                  value={m.expected_variant}
                />
                <Permission merchant initial={event?.merchant?.permission} />
                <div className="pair">
                  <Field
                    name="option"
                    label="Option name"
                    placeholder="Size"
                    value={m.option}
                  />
                  <Field
                    name="ceiling"
                    label="Item budget in request"
                    placeholder="80"
                    value={m.ceiling}
                  />
                </div>
              </details>
              {origin === "shopper" && (
                <label>
                  Shopper feedback
                  <select name="feedback">
                    <option value="">No direct feedback</option>
                    <option value="satisfied">Satisfied</option>
                    <option value="mixed">Mixed</option>
                    <option value="unsatisfied">Unsatisfied</option>
                  </select>
                </label>
              )}
            </>
          )}
        </div>
        <footer>
          {error && <div role="alert">{error}</div>}
          <button className="accent" disabled={busy}>
            {missing ? "Log attempt" : "Save investigation"} <ArrowRight />
          </button>
        </footer>
      </form>
    </dialog>
  );
}
function Sources({ start, api, state, openItem, link, probe, change }) {
  const [data, setData] = useState(null),
    [error, setError] = useState("");
  async function upload(e) {
    try {
      setData(null);
      setError("");
      setData(await api("traffic", await fileData(e.target.files[0])));
    } catch (err) {
      setError(err.message);
    }
  }
  return (
    <div className="wide">
      <div className="kicker">
        <Database /> Evidence channels
      </div>
      <h1>Sources</h1>
      <p>
        Review research probes, supplied answers, merchant checks and aggregate
        traffic separately.
      </p>
      {probe && <ProbeHistory {...{ state, openItem, change }} start={probe} />}
      <CollectionReceipts {...{ state, openItem }} />
      <ObservationHistory {...{ state, openItem, link }} />
      {[
        [
          "manual",
          "ChatGPT, Dots and Muse",
          "Record an answer you observed. Capture date and market travel with the case.",
        ],
        [
          "profound",
          "Profound",
          "Import one tracked answer from a v2 JSON export, including the prompt, region and citations.",
        ],
        [
          "responses",
          "OpenAI Responses API",
          "Import a completed JSON response with model, response ID and URL citations. This is a model test.",
        ],
        [
          "serpapi",
          "Google AI Overview and AI Mode",
          "Import one SerpApi result with answer text and reference links.",
        ],
      ].map(([k, title, help]) => (
        <div className="source" key={k}>
          <div>
            <h3>{title}</h3>
            <p>{help}</p>
          </div>
          <button onClick={() => start(k)}>
            {k === "manual" ? <Plus /> : <Upload />}
            {k === "manual" ? "Record" : "Import"}
          </button>
        </div>
      ))}
      <div className="source">
        <div>
          <h3>Shopify Storefront</h3>
          <p>
            Pair a dated variant file with an answer. Expand the Shopify check
            in the form to compare price, availability and a required option.
          </p>
        </div>
        <button onClick={() => start("manual")}>
          <Plus /> Compare
        </button>
      </div>
      <div className="source">
        <div>
          <h3>Google Search Console</h3>
          <p>
            Import a generative AI page report from the local connector. These
            aggregate signals cannot identify the answer to a particular query.
          </p>
        </div>
        <label className="upload">
          <Upload />
          Import
          <input
            aria-label="Search Console file"
            type="file"
            accept=".json"
            onChange={upload}
          />
        </label>
      </div>
      {error && <p role="alert">{error}</p>}
      {data && (
        <section className="traffic">
          <h3>{data.site}</h3>
          <p>
            {data.start} – {data.end} · Top pages only
          </p>
          <table>
            <thead>
              <tr>
                <th>Page</th>
                <th>Clicks</th>
                <th>Impressions</th>
              </tr>
            </thead>
            <tbody>
              {data.rows.map((x, i) => (
                <tr key={i}>
                  <td>
                    <a href={x.page} target="_blank" rel="noreferrer">
                      {x.page}
                    </a>
                  </td>
                  <td>{x.clicks}</td>
                  <td>{x.impressions}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!data.rows.length && <p>No rows returned. Coverage is unknown.</p>}
        </section>
      )}
    </div>
  );
}
const skillStudies = {
  cycle: "Improvement cycle",
  skills: "Version comparison",
  challenges: "Challenge cases",
  repeats: "Repeatability",
  completeness: "Completeness",
};
function Lab({ api, initialStudy }) {
  const [study, setStudy] = useState(initialStudy);
  const labStart = useRef(null);
  function openStudy(key) {
    setStudy(key);
    labStart.current?.scrollIntoView({ block: "start" });
  }
  const [rows, setRows] = useState([]),
    [error, setError] = useState("");
  useEffect(() => {
    api("lab")
      .then(setRows)
      .catch((e) => setError(e.message));
  }, []);
  return (
    <div className="wide lab" ref={labStart}>
      <div className="kicker">
        <FlaskConical />{" "}
        {study === "cycle"
          ? "Current and proposed workflows"
          : ["repeats", "completeness"].includes(study)
            ? "Public merchant evidence"
            : study === "challenges"
              ? "Merchant notes and fictional cases"
              : study === "merchant"
                ? "Public research probes"
                : "Synthetic only"}
      </div>
      <h1>
        {Object.hasOwn(skillStudies, study)
          ? "Skill evaluation"
          : study === "merchant"
            ? "Evidence sufficiency"
            : study === "reader"
              ? "Independent evidence checks"
              : study === "validation"
                ? "Validation and clarification"
                : study === "retrieval"
                  ? "Retrieval and evidence"
                  : study === "memory"
                    ? "Memory evaluation"
                    : "Consideration Set Engineering Lab"}
      </h1>
      {["paired", "single"].includes(study) && (
        <p>
          Choose the longest-lasting headphones within the shopper’s budget.
          These simulated decisions use two searches and never enter client
          reports.
        </p>
      )}
      <div className="switcher labTabs">
        {[
          ["paired", "Paired study"],
          ["single", "Single cases"],
          ["memory", "Memory"],
          ["retrieval", "Retrieval"],
          ["validation", "Validation"],
          ["reader", "Source reader"],
          ["merchant", "Merchant study"],
          ["skills", "Skills"],
        ].map(([k, label]) => (
          <button
            key={k}
            aria-pressed={
              study === k ||
              (k === "skills" && Object.hasOwn(skillStudies, study))
            }
            onClick={() => setStudy(k)}
          >
            {label}
          </button>
        ))}
      </div>
      {Object.hasOwn(skillStudies, study) && (
        <div className="quality-tabs" role="group" aria-label="Skill studies">
          {Object.entries(skillStudies).map(([key, name]) => (
            <button
              key={key}
              aria-pressed={key === study}
              onClick={() => setStudy(key)}
            >
              {name}
            </button>
          ))}
        </div>
      )}
      {study === "cycle" ? (
        <CycleLab setStudy={openStudy} />
      ) : study === "completeness" ? (
        <CompletenessLab setStudy={openStudy} />
      ) : study === "repeats" ? (
        <RepeatLab save={save} />
      ) : study === "challenges" ? (
        <ChallengeLab />
      ) : study === "skills" ? (
        <SkillLab save={save} />
      ) : study === "merchant" ? (
        <MerchantLab />
      ) : study === "reader" ? (
        <ReaderLab />
      ) : study === "validation" ? (
        <ValidationLab save={save} />
      ) : study === "retrieval" ? (
        <RetrievalLab save={save} />
      ) : study === "memory" ? (
        <MemoryLab api={api} save={save} />
      ) : study === "paired" ? (
        <Consideration api={api} save={save} fileData={fileData} />
      ) : (
        <>
          {error && <div role="alert">{error}</div>}
          <Routing api={api} />
          <div className="kicker">02　Recommendation and handoff</div>
          {[...new Set(rows.map((r) => r.category))].map((name) => (
            <section key={name}>
              <h3>{name}</h3>
              <p>{rows.find((r) => r.category === name).mission} · Target A</p>
              {rows
                .filter((r) => r.category === name)
                .map((r) => (
                  <details key={r.condition}>
                    <summary>
                      {r.condition}
                      <span>{r.title}</span>
                    </summary>
                    <p>
                      Delivered {r.delivered.join(", ")} · Chose {r.chosen} ·
                      Opened {r.opened}
                    </p>
                    <p>
                      Target included · {state(r.included, "Yes", "No")}　 Fit ·{" "}
                      {state(r.fit, "Yes", "No")}　 Variant ·{" "}
                      {state(r.handoff, "Matches", "Differs")}
                    </p>
                    <p>
                      Conditional recommendation ·{" "}
                      {r.eligible
                        ? r.matches + "/" + r.eligible
                        : "Unavailable (0 eligible)"}
                    </p>
                    {Object.entries(r.offers).map(([k, v]) => (
                      <div key={k}>
                        {k}　{Object.values(v).join(" / ")}
                      </div>
                    ))}
                    <p>
                      {r.owner} · {r.retest}
                    </p>
                    <p>{r.recheck}</p>
                  </details>
                ))}
            </section>
          ))}
        </>
      )}
    </div>
  );
}

function addNote(r, previous, selected) {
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
  const needs = (entry) => state(entry.offer_check?.meets, "pass", "fail");
  const changes =
    (r.offer && previous.offer
      ? " Recorded checks " + needs(previous) + " → " + needs(r) + "."
      : "") +
    (previous.delta != null && r.delta != null
      ? " Absolute price gap " +
        money(Math.abs(+previous.delta), x.currency) +
        " → " +
        money(Math.abs(+r.delta), y.currency) +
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
function App() {
  const brand = useIdentity(),
    connection = useConnection();
  const [projects, list] = useState([]),
    [active, activate] = useState(null),
    [error, fail] = useState("");
  useEffect(() => {
    request("projects")
      .then((items) => {
        list(items);
        if (
          [
            "#lab/memory",
            "#lab/retrieval",
            "#lab/validation",
            "#lab/reader",
            "#lab/merchant",
            ...Object.keys(skillStudies).map((k) => "#lab/" + k),
          ].includes(location.hash)
        ) {
          activate({ id: "new", study: location.hash.split("/")[1] });
          return;
        }
        if (location.hash === "#system") {
          activate({ id: "new", learning: true });
          return;
        }
        const [id, chat] = location.hash.slice(1).split("/");
        activate(
          items.some((p) => p.id === id)
            ? { id, chat, learning: chat === "memory" }
            : { id: "new", chat: id === "new" ? chat : null },
        );
      })
      .catch((e) => fail(e.message));
  }, []);
  function updateProject(p) {
    list((items) => [
      { id: p.id, name: p.name },
      ...items.filter((x) => x.id !== p.id),
    ]);
  }
  if (!active)
    return <div className="wide">{error || "Opening workspace…"}</div>;
  return (
    <>
      <Workspace
        key={active.id}
        {...{ active, projects, updateProject, brand, connection }}
        switchProject={(id) => activate({ id })}
      />
      {brand.studio && <BrandStudio brand={brand} />}
    </>
  );
}

function Workspace({
  active,
  projects,
  updateProject,
  switchProject,
  brand,
  connection,
}) {
  const { id: projectId } = active;
  const standalone = projectId === "new";
  const api = React.useCallback(
    (route, body, headers) =>
      request(
        (standalone ? "chats/" : "p/" + projectId + "/") + route,
        body,
        headers,
      ),
    [projectId],
  );
  const [workspace, setWorkspace] = useState(null),
    [state, setState] = useState(null);
  const [memoryId, focusMemory] = useState(null);
  const [mode, setMode] = useState(
      active.learning ? "learning" : active.study ? "lab" : "project",
    ),
    [menu, setMenu] = useState(false),
    [tab, goTab] = useState("chats");
  const [chatId, setChat] = useState(null),
    [selected, select] = useState(0),
    [draft, update] = useState({});
  const [modal, setModal] = useState(null),
    [editor, edit] = useState(""),
    [error, setError] = useState("");
  const [generation, reset] = useState(0);
  useEffect(() => {
    let alive = true;
    api("open")
      .then((data) => {
        if (!alive) return;
        setWorkspace(data.workspace);
        setState(data.state);
        if (data.state.chats.some((c) => c.id === active.chat))
          setChat(active.chat);
      })
      .catch((e) => setError(e.message));
    return () => {
      alive = false;
    };
  }, [api]);
  useEffect(() => {
    if (state && !(active.study && mode === "lab"))
      history.replaceState(
        null,
        "",
        mode === "learning"
          ? standalone
            ? "#system"
            : "#" + projectId + "/memory"
          : "#" + projectId + (chatId ? "/" + chatId : ""),
      );
  }, [projectId, chatId, state, mode, active.study]);
  const navigation = useRef(0);
  const go = (m) => {
    navigation.current++;
    setMode(m);
    setMenu(false);
    window.scrollTo(0, 0);
  };
  const openChat = (id = null) => {
    setChat(id);
    update({});
    reset((v) => v + 1);
    goTab("chats");
    go("project");
  };
  const fresh = () => openChat(null);
  const newChat = () => (standalone ? fresh() : switchProject("new"));
  if (!state) return <div className="wide">{error || "Opening project…"}</div>;
  const chat = state.chats.find((c) => c.id === chatId);
  const published = projectId === "Commerce";
  const { corrected } = coverage(state.observations);
  const cases = state.artefacts
    .filter((x) => x.kind === "investigation")
    .map((a) => ({
      ...a.data,
      key: a.id,
      parent: a.parent,
      chat: a.chat,
      corrected: corrected.has(a.data.acquisition?.id),
      quality: standalone ? undefined : state.quality?.[a.id],
      runs: (state.evidence_runs || [])
        .filter((v) => v.artefact === a.id)
        .reverse(),
      readings: (state.citation_checks || [])
        .filter((v) => v.artefact === a.id)
        .reverse()
        .map((v) => ({ ...v, comparison: state.reader_comparisons[v.id] })),
      reviews: (state.citation_reviews || []).filter(
        (v) => v.artefact === a.id,
      ),
      receipts: (state.collections || []).filter(
        (row) => row.artefact === a.id,
      ),
    }));
  if (published)
    cases.unshift({ ...workspace.case, key: "published", receipts: [] });
  cases.forEach((item) => {
    const parent = cases.findIndex((x) => x.key === item.parent);
    if (parent >= 0) addNote(item, cases[parent], parent);
  });
  async function change(action, fields, headers) {
    const result = await api(
      action,
      { ...fields, revision: state.revision },
      headers,
    );
    setState(result.state);
    if (!standalone) updateProject(result.state);
    return result;
  }
  async function send({ engine, ...fields }) {
    const current = navigation.current;
    const result = await change(
      engine === "rules" ? "message" : "live",
      { ...fields, chat: chatId },
      engine === "rules" ? undefined : connection.headers(engine),
    );
    if (current === navigation.current) setChat(result.chat);
  }
  async function submitEditor(values) {
    if (editor === "New project") {
      const item = await request("new-project", values);
      updateProject(item);
      switchProject(item.id);
    } else if (editor === "Rename chat") {
      await change("rename", { ...values, chat: chatId });
    } else await change("settings", values);
  }
  function openPlanner() {
    const plan = chat?.plan;
    if (plan) update({ fields: plan.inputs, plan });
    go("plan");
  }
  function openItem(item) {
    setChat(item.chat);
    if (item.kind === "plan") {
      update({ fields: item.data.inputs, plan: item.data });
      go("plan");
    } else {
      update({});
      select(cases.findIndex((c) => c.key === item.id));
      go("case");
    }
  }
  const start = (kind = "manual", retest = null) => {
    setModal({ kind, retest });
    setMenu(false);
  };
  const beginProbe = standalone
    ? null
    : (initial) => {
        setMenu(false);
        setModal({ probe: initial });
      };
  async function executeProbe(id, headers) {
    const result = await change(
      "approve-probe",
      { id, approve: true },
      headers,
    );
    setModal(null);
    const briefs = result.state.artefacts.filter(
      (a) => a.kind === "investigation",
    );
    const pos = briefs.findIndex((item) => item.id === result.receipt.artefact);
    if (pos < 0) return go("sources");
    select(pos + (published ? 1 : 0));
    setChat(briefs[pos].chat);
    go("case");
  }
  async function add(observation) {
    const saved = await change("observe", {
      chat: modal.event?.parent
        ? state.artefacts.find((a) => a.id === modal.event.parent)?.chat || null
        : chatId,
      parent: modal.event?.parent || modal.retest?.key || null,
      observation,
    });
    setModal(null);
    if (!saved.artefact) return go("sources");
    setChat(saved.chat);
    select(
      saved.duplicate
        ? cases.findIndex((c) => c.key === saved.artefact)
        : cases.length,
    );
    go("case");
  }
  async function savePlan() {
    const { plan, catalogue, variant } = draft;
    const result = await change("save-plan", {
      chat: chatId,
      inputs: plan.inputs,
      queries: plan.scenarios.map((q) => q.text),
      catalogue: catalogue || null,
      variant: variant || null,
    });
    openChat(result.chat);
  }
  const r = cases[selected],
    show = mode === "case" || mode === "retest";
  const names = {
    case: "Investigation",
    retest: "Retest",
    plan: "Plan investigation",
    sources: "Sources",
    lab: "Evaluation lab",
    learning: standalone ? "System map" : "Validation memory",
    project: chat ? "Chat" : standalone ? "New chat" : "Project",
  };
  return (
    <div className="shell">
      {menu && (
        <button
          className="veil"
          aria-label="Close navigation"
          onClick={() => setMenu(false)}
        />
      )}
      <aside className={menu ? "shown" : ""}>
        <div className="brand">
          <Tess /> Tess
        </div>
        <button className="new" onClick={newChat}>
          <Plus /> New chat
        </button>
        <nav>
          <button
            className={mode === "plan" ? "current" : ""}
            onClick={openPlanner}
          >
            <FileText /> Plan investigation
          </button>
          <button onClick={() => start()}>
            <ShoppingBag /> Record observation
          </button>
          <button
            className={mode === "sources" ? "current" : ""}
            onClick={() => go("sources")}
          >
            <Database /> Sources
          </button>
        </nav>
        <div className="label">Projects</div>
        <button
          onClick={() => {
            edit("New project");
            setMenu(false);
          }}
        >
          <FolderPlus /> New project
        </button>
        <div className="projectList">
          {projects.map((p) => (
            <button
              key={p.id}
              className={p.id === projectId ? "current" : ""}
              title={p.name}
              onClick={() =>
                p.id === projectId ? fresh() : switchProject(p.id)
              }
            >
              <FolderOpen />
              <span>{p.name}</span>
            </button>
          ))}
        </div>
        <div className="label">
          {standalone ? "Standalone chats" : "Project chats"}
        </div>
        {!standalone && (
          <button onClick={fresh}>
            <Plus /> New chat in project
          </button>
        )}
        <div className="recent">
          {state.chats.map((c) => (
            <button
              key={c.id}
              className={chatId === c.id ? "current" : ""}
              title={c.name}
              onClick={() => openChat(c.id)}
            >
              <MessageSquareText />
              <span>{c.name}</span>
            </button>
          ))}
        </div>
        <div className="bottom">
          <button
            className={mode === "learning" ? "current" : ""}
            onClick={() => go("learning")}
          >
            <Workflow />
            {standalone ? "How Tess learns" : "Validation memory"}
          </button>
          <button
            className={mode === "lab" ? "current" : ""}
            onClick={() => go("lab")}
          >
            <FlaskConical /> Evaluation lab
          </button>
          <div className="local">
            <Monitor />{" "}
            {workspace.connection.demo
              ? "Demo · Your own key"
              : "Personal workspace"}
          </div>
        </div>
      </aside>
      <main key={mode + generation}>
        <header className="top">
          <button
            aria-label="Menu"
            className="hamburger"
            onClick={() => setMenu(true)}
          >
            <Menu />
          </button>
          <button className="breadcrumb" onClick={fresh}>
            {state.name}
          </button>
          <span className="slash">/</span>
          {names[mode]}
          {mode === "project" && !workspace.connection.demo && (
            <button
              className="identityButton"
              aria-label="Tess in motion"
              onClick={() => brand.open(true)}
            >
              <Shapes />
              <span>Tess in motion</span>
            </button>
          )}
          {mode !== "project" && chat && (
            <button className="backChat" onClick={() => openChat(chatId)}>
              View chat
            </button>
          )}
          {show && (
            <button
              className="jump"
              onClick={() => document.getElementById("brief")?.scrollIntoView()}
            >
              Brief <ArrowDown />
            </button>
          )}
        </header>
        {mode === "project" && (
          <ProjectView
            {...{
              state,
              chat,
              workspace,
              edit,
              send,
              tab,
              goTab,
              openChat,
              openItem,
              save,
              openPlanner,
            }}
            remember={async (fields) => {
              const result = await change("remember-check", fields);
              focusMemory(result.case);
              go("learning");
            }}
            validate={(claim) =>
              api("validate", { claim, revision: state.revision })
            }
            reviewMatch={(fields) => change("review-match", fields)}
            suggest={(fields) =>
              api("suggest", { ...fields, revision: state.revision })
            }
            newChat={newChat}
            connection={connection}
            standalone={standalone}
            fresh={fresh}
            upload={(data) => change("upload", data)}
            example={
              published
                ? () => {
                    select(0);
                    setChat(null);
                    go("case");
                  }
                : null
            }
          />
        )}
        {r && show && (
          <div className="columns">
            <div className="story" key={mode}>
              {mode === "case" ? (
                <Evidence
                  r={r}
                  files={state.files}
                  change={change}
                  api={api}
                  revision={state.revision}
                >
                  {!standalone &&
                    r.key !== "published" &&
                    (!r.corrected || r.receipts.length > 0) && (
                      <NextObservation
                        key={r.key + state.revision}
                        report={r}
                        revision={state.revision}
                        rows={r.receipts}
                        {...{ api, change }}
                      />
                    )}
                  {beginProbe && r.key !== "published" && !r.corrected && (
                    <button
                      className="primary"
                      onClick={() =>
                        beginProbe({
                          question: r.capture.question,
                          market: r.capture.market,
                          target: r.comparison.target,
                        })
                      }
                    >
                      Probe this question <ArrowRight />
                    </button>
                  )}
                </Evidence>
              ) : (
                <Retest
                  r={r}
                  back={() => go("case")}
                  start={() =>
                    start(
                      {
                        "Model API export": "responses",
                        "SerpApi export": "serpapi",
                        "Profound export": "profound",
                      }[r.capture.source] || "manual",
                      r,
                    )
                  }
                />
              )}
            </div>
            <div className="inspector" id="brief">
              <header>
                <FileText />
                Investigation brief
                <button onClick={() => exportBrief(r)}>
                  <Download /> Export
                </button>
              </header>
              <Brief
                r={r}
                planning={mode === "retest"}
                retest={() => go(mode === "case" ? "retest" : "case")}
              />
            </div>
          </div>
        )}
        {mode === "plan" && (
          <Planner
            {...{ draft, update, workspace, api, fileData, save, savePlan }}
            probe={beginProbe}
            capture={(plan, q) =>
              setModal({
                kind: "manual",
                proposed: {
                  method: plan.method,
                  capture: { question: q.text, market: plan.inputs.market },
                  comparison: {
                    target: plan.inputs.product,
                    expected_sku: plan.inputs.sku,
                  },
                },
              })
            }
          />
        )}
        {mode === "learning" && (
          <Learning
            {...{ standalone, state, api, openItem, fresh }}
            focus={memoryId}
            feedback={(fields) => change("validation-feedback", fields)}
          />
        )}
        {mode === "sources" && (
          <Sources
            {...{ start, api, state, openItem, change }}
            probe={beginProbe}
            link={(event, retry) =>
              setModal({ kind: event.kind, event, retry })
            }
          />
        )}
        {mode === "lab" && (
          <Lab api={api} initialStudy={active.study || "paired"} />
        )}
      </main>
      {modal?.probe && (
        <ProbeDialog
          initial={modal.probe}
          close={() => setModal(null)}
          api={api}
          revision={state.revision}
          chat={chatId}
          execute={executeProbe}
        />
      )}
      {modal && !modal.probe && (
        <Import
          close={() => setModal(null)}
          add={add}
          initial={modal.kind}
          retest={modal.retest}
          event={modal.event}
          retry={modal.retry}
          proposed={modal.proposed}
        />
      )}
      {editor && (
        <EditDialog
          type={editor}
          initial={
            editor === "Rename chat"
              ? chat
              : editor === "Project settings"
                ? state
                : null
          }
          close={() => edit("")}
          submit={submitEditor}
        />
      )}
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
