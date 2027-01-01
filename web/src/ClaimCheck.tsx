import type { Claim, Validation } from "./features/evidence/contracts";
import type { LibraryState } from "./features/chat/contracts";
import React, { useState } from "react";

export const fields: Record<string, string> = {
  price: "Price",
  shipping_fee: "Shipping fee",
  return_days: "Return window (days)",
  repair_days: "Repair time (days)",
  refund_days: "Refund time (days)",
  service_days: "Service time (days)",
};
const scope = {
  product: "Product",
  market: "Market",
  sku: "SKU (if applicable)",
};

export const decisionLabels: Record<string, string> = {
  ask_sku: "Ask for SKU",
  found: "Value found",
  supported: "Supported",
  contradicted: "Contradicted",
  hold: "Withhold",
  withdraw: "Withdraw feedback",
};
export default function ClaimCheck({
  validate,
  inputs = {},
  state,
  remember,
}: {
  state: LibraryState;
  inputs?: Partial<Claim>;
  validate: (claim: Claim) => Promise<Validation>;
  remember: (body: Record<string, unknown>) => Promise<void>;
}) {
  const [baseline, link] = useState("");
  const [prediction, predict] = useState("");

  async function record(e: React.FormEvent<HTMLFormElement>) {
    if (!result?.stamp) return;
    e.preventDefault();
    wait(true);
    fail("");
    try {
      await remember({
        claim,
        stamp: result.stamp,
        observation: baseline || null,
        prediction,
      });
    } catch (e) {
      fail(e instanceof Error ? e.message : "Unavailable");
    } finally {
      wait(false);
    }
  }
  const [claim, setClaim] = useState({
    product: inputs.product || "",
    market: inputs.market || "",
    sku: inputs.sku || "",
    field: "price",
    value: "",
  });
  const observations = state.artefacts
    .filter((a) => a.kind === "investigation")
    .filter(
      (a) =>
        a.kind === "investigation" &&
        a.data.capture.market.toLowerCase() ===
          claim.market.trim().toLowerCase(),
    );
  const [result, show] = useState<Validation | null>(null),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  function change(key: string, value: string) {
    setClaim({
      ...claim,
      [key]: value,
      ...(key === "field" ? { value: "" } : {}),
    });
    link("");
    predict("");
    show(null);
    fail("");
  }
  async function check(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    show(null);
    fail("");
    wait(true);
    try {
      show(await validate(claim));
    } catch (e) {
      fail(e instanceof Error ? e.message : "Unavailable");
    } finally {
      wait(false);
    }
  }
  return (
    <details className="claimCheck">
      <summary>Check a claim</summary>
      <p>
        Check current project files offline. Leave the proposed value blank to
        look it up. Only you can decide which product and market matter.
      </p>
      {inputs.product && (
        <small>
          Starting with the chat’s planning fields. Confirm the scope below.
        </small>
      )}
      <form onSubmit={check}>
        <div className="checkFields">
          {(["product", "market", "sku"] as const).map((key) => (
            <label key={key}>
              {scope[key]}
              <input
                disabled={busy}
                maxLength={240}
                value={claim[key]}
                onChange={(e) => change(key, e.target.value)}
              />
            </label>
          ))}
          <label>
            Property
            <select
              disabled={busy}
              value={claim.field}
              onChange={(e) => change("field", e.target.value)}
            >
              {Object.entries(fields).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Proposed value
            <input
              disabled={busy}
              placeholder={
                claim.field.endsWith("_days") ? "e.g. 14" : "e.g. GBP 49"
              }
              maxLength={30}
              value={claim.value}
              onChange={(e) => change("value", e.target.value)}
            />
          </label>
          <button disabled={busy} className="primary">
            {busy ? "Checking…" : "Check project files"}
          </button>
        </div>
      </form>
      {error && <p role="alert">{error}</p>}
      <div role="status">
        {result && (
          <>
            <p>
              <strong>{result.reason}</strong>
            </p>
            {result.options?.map((sku) => (
              <button key={sku} onClick={() => change("sku", sku)}>
                {sku}
              </button>
            ))}
            <small>
              {result.checked} files checked · {result.excluded} expired or
              unrecognised · No external requests or saved changes
            </small>
            {result.citations.map((c) => (
              <p key={c.id}>
                <strong>
                  {fields[c.field]} · {c.value}
                </strong>{" "}
                · {c.product} · {c.market} {c.sku}
                <br />
                {c.name} · {c.kind} · {c.source} · Review by {c.review_by}
              </p>
            ))}
          </>
        )}
      </div>
      {result?.prior && (
        <p className="memoryStatus">
          Previous analyst feedback · {result.prior.status}{" "}
          {result.prior.expected &&
            " · Expected " + decisionLabels[result.prior.expected]}
          . The check used current files independently.
        </p>
      )}
      {result?.stamp && (
        <details>
          <summary>Save to validation memory</summary>
          <form onSubmit={record} className="rememberCheck">
            <label>
              Baseline observation
              <select value={baseline} onChange={(e) => link(e.target.value)}>
                <option value="">Standalone check</option>
                {observations.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.data.capture.surface} · {a.data.capture.captured} ·{" "}
                    {a.name} · {a.data.capture.question}
                  </option>
                ))}
              </select>
            </label>
            <small>
              Choose a recorded answer from this market only when it concerns
              the same product and need.
            </small>
            <label>
              Prediction{!baseline && " (optional)"}
              <textarea
                rows={2}
                required={!!baseline}
                maxLength={600}
                value={prediction}
                onChange={(e) => predict(e.target.value)}
                placeholder="What change would you expect on a retest?"
              />
            </label>
            <button className="primary" disabled={busy}>
              Save check
            </button>
          </form>
        </details>
      )}
      <details>
        <summary>What counts as a source?</summary>
        <p>
          Upload one labelled record per text file in Knowledge files. Use
          merchant or web for the record type. Include a source and review date.
          Omit SKU for a product-wide fact.
        </p>
        <pre>{`Record: merchant
Product: Alder
Market: UK
SKU: A1
Source: UK store terms
Review_by: 2027-03-01
Price: GBP 49
Shipping_fee: GBP 4
Return_days: 30
Refund_days: 5
Service_days: 3
Repair_days: 7`}</pre>
        <small>
          Include only the properties you can support. A file comparison cannot
          authenticate a source.
        </small>
      </details>
    </details>
  );
}
