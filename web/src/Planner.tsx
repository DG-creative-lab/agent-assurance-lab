import { useWorkspaceAccess } from "./shared/access";
import type { Plan, Draft } from "./features/chat/contracts";
import type { save as download, fileData as readFile } from "./shared/format";
type Props = {
  editable: boolean;
  workspace: { options: Record<string, string> };
  draft: Draft;
  update: (draft: Draft) => void;
  api: {
    (
      key: "plan",
      body: Pick<Draft, "fields" | "catalogue" | "variant">,
    ): Promise<Plan>;
    (
      key: "product",
      body: Draft["catalogue"],
    ): Promise<NonNullable<Draft["product"]>>;
  };
  fileData: typeof readFile;
  save: typeof download;
  savePlan: () => Promise<void>;
  verifiedExport: () => Promise<unknown>;
  capture: (plan: Plan, scenario: Plan["scenarios"][number]) => void;
  probe:
    | ((data: { question: string; target: string; market: string }) => void)
    | null;
};
import React, { useState } from "react";
import { ArrowRight, Download, FileText } from "lucide-react";
const empty = {
  entry: "question",
  involvement: "guided",
  request: "",
  product: "",
  market: "",
  need: "",
  audience: "",
  sku: "",
  source: "",
  restriction: "",
  review_by: "",
};
const example =
  "Product: Taster Trio\nMarket: UK\nAudience: a shopper avoiding caffeine\nNeed: a pack containing only decaf capsules\nRestriction: Exclude mixed packs containing caffeinated coffee.\nSource: Example buyer requirement";
export default function Planner({
  editable,
  workspace,
  draft,
  update,
  api,
  fileData,
  save,
  savePlan,
  verifiedExport,
  capture,
  probe,
}: Props) {
  const access = useWorkspaceAccess();
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const { fields, plan, product, catalogue, variant } = draft;
  const f = {
    ...empty,
    method: Object.keys(workspace.options)[0] ?? "",
    ...fields,
  };
  const change = (patch: Draft["fields"]) => {
    setError("");
    update({ ...draft, fields: { ...f, ...patch }, plan: null });
  };
  const input = (
    name: keyof typeof empty,
    label: string,
    placeholder = "",
    type = "text",
  ) => (
    <label>
      {label}
      <input
        value={f[name]}
        type={type}
        placeholder={placeholder}
        maxLength={1000}
        onChange={(e) => change({ [name]: e.target.value })}
      />
    </label>
  );
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const plan = await api("plan", { fields: f, catalogue, variant });
      update({ ...draft, fields: plan.inputs, plan });
      requestAnimationFrame(() =>
        document
          .getElementById("review-plan")
          ?.scrollIntoView({ block: "start" }),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed.");
    } finally {
      setBusy(false);
    }
  }
  async function attach(form: FormData | null) {
    setError("");
    setBusy(true);
    try {
      const file = form?.get("productFile");
      if (form && !(file instanceof File))
        throw Error("Choose a product file.");
      const catalogue =
        form && file instanceof File
          ? {
              product: await fileData(file),
              url: form.get("url"),
              observed: form.get("observed"),
            }
          : { example: "roastworks" };
      const product = await api("product", catalogue);
      update({
        catalogue,
        product,
        variant: product.variants.length === 1 ? product.variants[0]?.id : "",
        plan: null,
        fields: { ...f, product: f.product || product.title },
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed.");
    } finally {
      setBusy(false);
    }
  }
  const sample = () =>
    update({
      fields: {
        ...empty,
        entry: "brief",
        request: example,
        involvement: "draft",
        method: workspace.options.recommendation_fit
          ? "recommendation_fit"
          : f.method,
      },
    });
  const selected = product?.variants.find((v) => v.id === variant);
  return (
    <div className="columns planner">
      <div className="story">
        <div className="kicker">Investigation planner</div>
        {!editable ? (
          <>
            <h1>Saved plan</h1>
            {access?.prepare && (
              <p>
                This plan or its chat uses an unavailable method. Start a new
                chat to continue.
              </p>
            )}
            <p>{f.request}</p>
          </>
        ) : (
          <>
            <h1>Where should we start?</h1>
            <p>
              Bring one shopper question or a campaign brief. Use public or
              sanitised data only. Save a reviewed plan to keep it with the
              chat.
            </p>
            <div className="switcher">
              {["question", "brief"].map((key) => (
                <button
                  disabled={busy}
                  key={key}
                  aria-pressed={f.entry === key}
                  onClick={() => change({ entry: key })}
                >
                  {key === "question" ? "Shopper question" : "Campaign brief"}
                </button>
              ))}
            </div>
            <form onSubmit={submit}>
              <fieldset disabled={busy}>
                <label>
                  {f.entry === "question"
                    ? "Shopper’s exact question"
                    : "Brief or business objective"}
                  <textarea
                    required
                    rows={f.entry === "question" ? 3 : 6}
                    maxLength={4000}
                    placeholder={
                      f.entry === "question"
                        ? "Which coffee pods are suitable for my Original machine?"
                        : example
                    }
                    value={f.request}
                    onChange={(e) => change({ request: e.target.value })}
                  />
                </label>
                {f.entry === "brief" && (
                  <small>
                    Label Product, Market, Need and Audience on separate lines
                    to fill empty fields. Explicit fields take priority.
                  </small>
                )}
                <div className="pair">
                  <label>
                    Method
                    <select
                      value={f.method}
                      onChange={(e) => change({ method: e.target.value })}
                    >
                      {Object.entries(workspace.options).map(([id, name]) => (
                        <option key={id} value={id}>
                          {name}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Planning help
                    <select
                      value={f.involvement}
                      onChange={(e) => change({ involvement: e.target.value })}
                    >
                      <option value="guided">Ask one at a time</option>
                      <option value="draft">Draft a test plan</option>
                      <option value="review">One query only</option>
                    </select>
                  </label>
                </div>
                <div className="pair">
                  {input("product", "Product or brand")}
                  {input("market", "Market", "UK")}
                </div>
                {input(
                  "need",
                  "Shopper need",
                  "a pack containing only decaf capsules",
                )}
                <details>
                  <summary>Client context and restrictions</summary>
                  <small>
                    Working assumptions only. Saving this plan keeps a copy in
                    the chat without changing any defaults.
                  </small>
                  {input("audience", "Audience", "an Original machine owner")}
                  {input("restriction", "When should this offer be excluded?")}
                  {input("source", "Source or client contact role")}
                  <div className="pair">
                    {input("review_by", "Review by", "", "date")}
                    {input("sku", "Expected SKU")}
                  </div>
                </details>
                <button
                  className="accent"
                  disabled={busy || (!!product && !selected)}
                >
                  Review plan <ArrowRight />
                </button>
              </fieldset>
            </form>
            <div className="plannerActions">
              <button
                className="bare"
                onClick={() =>
                  update({
                    ...draft,
                    fields: { ...f, request: "", need: "" },
                    plan: null,
                  })
                }
                disabled={busy}
              >
                Reuse context
              </button>
              <button disabled={busy} onClick={() => update({})}>
                Reset draft
              </button>
            </div>
            {error && <p role="alert">{error}</p>}
            {access?.shopify !== false && (
              <details open={!!product}>
                <summary>Check a public Shopify listing</summary>
                {product ? (
                  <>
                    <p>
                      <a target="_blank" rel="noreferrer" href={product.source}>
                        {product.title} · {product.seller}
                      </a>{" "}
                      · {product.observed}
                    </p>
                    {catalogue?.example === "roastworks" && (
                      <p>
                        The merchant describes a mixed pack with one decaf
                        blend. Check the full contents before calling it
                        all-decaf. This is a dated public example.
                      </p>
                    )}
                    <label>
                      Returned variant
                      <select
                        value={variant}
                        onChange={(e) =>
                          update({
                            ...draft,
                            plan: null,
                            variant: e.target.value,
                          })
                        }
                      >
                        <option value="">Choose a variant</option>
                        {product.variants.map((v) => (
                          <option key={v.id} value={v.id}>
                            {v.variant} · {v.id}
                          </option>
                        ))}
                      </select>
                    </label>
                    {selected && (
                      <p>
                        {selected.available
                          ? "Listed available"
                          : "Listed unavailable"}{" "}
                        · SKU {selected.sku || "unknown"} · Raw price{" "}
                        {selected.raw_price}. Currency unconfirmed.
                      </p>
                    )}
                    <button
                      disabled={busy}
                      onClick={() => update({ fields: f })}
                    >
                      Detach listing
                    </button>
                  </>
                ) : (
                  <>
                    <p>
                      Inspect a saved Ajax product file without visiting the
                      store. A listing cannot prove which item a shopper
                      received.
                    </p>
                    <button
                      disabled={busy}
                      className="bare"
                      onClick={() => attach(null)}
                    >
                      Load Roastworks observation
                    </button>
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        attach(new FormData(e.currentTarget));
                      }}
                    >
                      <label>
                        Public product page URL
                        <input name="url" type="url" required />
                      </label>
                      <label>
                        Observation date
                        <input required name="observed" type="date" />
                      </label>
                      <label>
                        Product JSON
                        <input
                          name="productFile"
                          type="file"
                          accept=".json"
                          required
                        />
                      </label>
                      <button type="submit" disabled={busy}>
                        Inspect product
                      </button>
                    </form>
                  </>
                )}
              </details>
            )}
          </>
        )}
      </div>
      <div className="inspector">
        <header>
          <FileText /> Plan for review{" "}
          {editable && plan && (!plan.listing || catalogue) && (
            <button
              disabled={busy}
              onClick={async () => {
                setBusy(true);
                try {
                  await savePlan();
                } catch (err) {
                  setError(
                    err instanceof Error ? err.message : "Request failed.",
                  );
                  setBusy(false);
                }
              }}
            >
              Save plan
            </button>
          )}
          {plan && (
            <button
              disabled={busy || access?.export === false}
              onClick={async () => {
                setBusy(true);
                setError("");
                try {
                  // Preserve unsaved query edits only after rechecking the source snapshot.
                  await verifiedExport();
                  save(
                    "plan.json",
                    "application/json",
                    JSON.stringify(plan, null, 2),
                  );
                } catch (err) {
                  setError(
                    err instanceof Error ? err.message : "Export failed.",
                  );
                } finally {
                  setBusy(false);
                }
              }}
            >
              <Download /> Export
            </button>
          )}
        </header>
        <div id="review-plan" className="paper" aria-live="polite">
          {!plan ? (
            <>
              <div className="flag">Local planning</div>
              <h2>What would make this a good choice?</h2>
              <p>
                Start with the shopper’s need. The planner checks what’s missing
                and proposes a way to test the decision.
              </p>
              <p>
                Try the mixed coffee pack example. Does one decaf blend make the
                whole pack suitable?
              </p>
              <button className="primary" disabled={busy} onClick={sample}>
                Load example brief <ArrowRight />
              </button>
            </>
          ) : (
            <>
              <div className="flag">
                {plan.method} · {plan.context_status}
              </div>
              <h2>{plan.questions[0] || plan.inputs.product}</h2>
              {plan.questions.slice(1).map((q) => (
                <p key={q}>{q}</p>
              ))}
              <p>
                {plan.inputs.market || "Market pending"} ·{" "}
                {plan.inputs.audience || "Audience unspecified"}
              </p>
              {plan.listing && !catalogue && (
                <p>
                  Saved listing from {plan.listing.seller} ·{" "}
                  {plan.listing.observed}. Attach the product file again to
                  check a new version. A fresh draft uses only the planning
                  fields.
                </p>
              )}
              {plan.checks.map((c) => (
                <p key={c}>{c}</p>
              ))}
              {plan.scenarios.map((q, i) => (
                <div className="scenario" key={q.kind}>
                  <div className="tag">{q.kind} · proposed</div>
                  <textarea
                    aria-label={q.kind + " query"}
                    readOnly={!editable}
                    value={q.text}
                    maxLength={4000}
                    onChange={(e) =>
                      update({
                        ...draft,
                        plan: {
                          ...plan,
                          scenarios: plan.scenarios.map((v, j) =>
                            i === j ? { ...v, text: e.target.value } : v,
                          ),
                        },
                      })
                    }
                  />
                  {editable && plan.ready && access?.upload !== false && (
                    <button
                      className="primary"
                      disabled={!q.text.trim()}
                      onClick={() => capture(plan, q)}
                    >
                      Record an observed answer <ArrowRight />
                    </button>
                  )}
                  {plan.ready && probe && (
                    <button
                      className="bare"
                      disabled={!q.text.trim()}
                      onClick={() =>
                        probe({
                          question: q.text,
                          target: plan.inputs.product,
                          market: plan.inputs.market,
                        })
                      }
                    >
                      Run research probe <ArrowRight />
                    </button>
                  )}
                </div>
              ))}
              {plan.ready && (
                <ol>
                  {plan.steps.map((step) => (
                    <li key={step}>{step}</li>
                  ))}
                </ol>
              )}
              <p>{plan.next}.</p>
            </>
          )}
          <small className="caveat">
            Rule-based draft. No model calls, charges, publishing or policy
            changes. A person reviews the questions and supplies the observed
            answers.
          </small>
        </div>
      </div>
    </div>
  );
}
