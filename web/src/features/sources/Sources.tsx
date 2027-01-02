import { useWorkspaceAccess } from "../../shared/access";
import React, { useState, useEffect, useRef } from "react";
import type {
  HistoryProps,
  ProbeProps,
  Attempt,
  Link,
  Read,
  Submission,
  traffic,
} from "./contracts";
import { ProbeHistory } from "../../Probes";
import { CollectionReceipts } from "../../Acquisition";
import {
  Acquisition,
  ObservationHistory,
  Permission,
} from "../../Observations";
import { X, Database, ArrowRight, Plus, Upload } from "lucide-react";
import { fileData } from "../../shared/format";
export type Prefill = {
  capture?: Partial<Record<"surface" | "question" | "market", string>>;
  comparison?: Partial<
    Record<
      | "ceiling"
      | "currency"
      | "expected_sku"
      | "expected_variant"
      | "option"
      | "required"
      | "target",
      string
    >
  >;
  method?: string;
  offer?: unknown;
};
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
function Field({
  name,
  label,
  area = false,
  value = "",
  ...props
}: {
  label: string;
  name: string;
  area?: boolean;
  value?: string;
  required?: boolean;
  inputMode?: React.HTMLAttributes<HTMLInputElement>["inputMode"];
  type?: string;
  placeholder?: string;
  accept?: string;
  maxLength?: number;
}) {
  const Tag = area ? "textarea" : "input";
  return (
    <label>
      {label}
      <Tag name={name} defaultValue={value} {...props} />
    </label>
  );
}
export function Import({
  close,
  add,
  initial,
  retest,
  proposed,
  event,
  retry,
}: {
  close: () => void;
  add: (item: Submission) => Promise<void>;
  initial: string;
  retest?: Prefill | null;
  proposed?: Prefill;
  event?: Attempt;
  retry?: boolean;
}) {
  const access = useWorkspaceAccess();
  const canCompare = !access || (access.upload && access.shopify);
  const [attempt] = useState(() => crypto.randomUUID()),
    [status, result] = useState<string>(
      event && !retry ? event.status : "observed",
    ),
    [origin, classify] = useState<string>(
      event?.origin ||
        (proposed || initial !== "manual" ? "research_probe" : "unknown"),
    );
  const missing = status !== "observed";
  const [kind, setKind] = useState(initial),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const ref = useRef<HTMLDialogElement>(null);
  const c = event || retest?.capture || proposed?.capture || {},
    m = retest?.comparison || proposed?.comparison || {};
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  const manual = kind === "manual";
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const form = new FormData(e.currentTarget),
      get = (k: string) => String(form.get(k) || "").trim();
    const collect = (keys: string) =>
      Object.fromEntries(keys.split(" ").map((k) => [k, get(k)]));
    try {
      const acquisition: Submission["acquisition"] = {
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
      const shop = canCompare ? form.get("shopify") : null,
        file = form.get("file");
      if (!manual && !(file instanceof File)) throw Error("Choose an export.");
      if (shop instanceof File && shop.size)
        acquisition.merchant_permission =
          get("merchant_permission") || "unknown";
      await add({
        kind,
        acquisition,
        shopify:
          shop instanceof File && shop.size ? await fileData(shop) : null,
        data: !manual && file instanceof File ? await fileData(file) : null,
        capture: collect("surface market captured question answer link"),
        comparison: collect(
          "target required offered expected_sku expected_variant selected_sku currency quoted landed destination landing_date seller option ceiling feedback change",
        ),
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unavailable");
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
              {canCompare && (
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
              )}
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
export function Sources({
  start,
  api,
  state,
  openItem,
  link,
  probe,
  change,
}: HistoryProps & {
  api: Read;
  start: (kind: string) => void;
  link: Link;
  probe: ProbeProps["start"] | null;
  change: ProbeProps["change"];
}) {
  const access = useWorkspaceAccess();
  const [data, setData] = useState<ReturnType<typeof traffic.parse> | null>(
      null,
    ),
    [error, setError] = useState("");
  async function upload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      setData(null);
      setError("");
      setData(await api("traffic", await fileData(file)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unavailable");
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
      {(probe || (access && !!state.probes?.length)) && (
        <ProbeHistory {...{ state, openItem, change }} start={probe} />
      )}
      <CollectionReceipts {...{ state, openItem }} />
      <ObservationHistory {...{ state, openItem, link }} />
      {access?.upload !== false && (
        <>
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
              <button onClick={() => start(k ?? "manual")}>
                {k === "manual" ? <Plus /> : <Upload />}
                {k === "manual" ? "Record" : "Import"}
              </button>
            </div>
          ))}
          {access?.shopify !== false && (
            <div className="source">
              <div>
                <h3>Shopify Storefront</h3>
                <p>
                  Pair a dated variant file with an answer. Expand the Shopify
                  check in the form to compare price, availability and a
                  required option.
                </p>
              </div>
              <button onClick={() => start("manual")}>
                <Plus /> Compare
              </button>
            </div>
          )}
          <div className="source">
            <div>
              <h3>Google Search Console</h3>
              <p>
                Import a generative AI page report from the local connector.
                These aggregate signals cannot identify the answer to a
                particular query.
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
        </>
      )}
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
