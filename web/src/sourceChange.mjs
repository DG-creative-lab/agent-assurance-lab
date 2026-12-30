// Compare the body only. The server owns eligibility and the decision to queue.
function words(file) {
  const text = file.text.replaceAll("\r\n", "\n");
  return text
    .slice(text.indexOf("\n\n") + 2)
    .trim()
    .split(/\s+/);
}

export function firstChange(previous, current) {
  const a = words(previous),
    b = words(current);
  let index = 0;
  while (index < a.length && a[index] === b[index]) index++;
  if (index === a.length && index === b.length) return null;
  function excerpt(tokens) {
    const start = Math.max(0, index - 5);
    const text = tokens.slice(start, index + 9).join(" ");
    return (
      (start ? "… " : "") +
      text.slice(0, 180) +
      (text.length > 180 || tokens.length > index + 9 ? " …" : "")
    );
  }
  return { earlier: excerpt(a), latest: excerpt(b) };
}

export const impactReasons = {
  value_retained:
    "The same named price or pack options appear in both notes. Other details may differ.",
  value_changed:
    "A different number appears in the new note. Check which item and terms it describes.",
  quote_missing:
    "The earlier excerpt is missing or reworded. Check whether the claim still holds.",
  context_changed:
    "The excerpt remains, but the surrounding text changed. Check for exceptions.",
  unresolved:
    "The earlier check did not establish support. Revisit it with the new evidence.",
  scope:
    "The evidence history needs review before these notes can be compared.",
};

// Resolve the exact historical receipt. Never substitute a later assessment.
export function linkedClaim(state, caseId, entry) {
  const [ledger, index, step] = entry.ref;
  const row = state[ledger]?.[index];
  if (!row || row.artefact !== caseId) return null;
  const plan = row.plan || row;
  const read = ledger === "evidence_runs" ? row.steps?.[step] : row;
  const source = ledger === "evidence_runs" ? plan.sources?.[step] : plan;
  if (source?.file !== entry.file || !read) return null;
  const assessment = read.assessment || read;
  return {
    claim: plan.claim,
    quote: assessment.quote,
    verdict: assessment.verdict,
    origin:
      ledger === "citation_reviews"
        ? "Analyst"
        : ledger === "citation_checks"
          ? "Reader"
          : "Investigation",
  };
}

const percent = new Intl.NumberFormat("en-GB", {
  style: "percent",
  maximumFractionDigits: 1,
});
export const reviewPercent = (n) => (n == null ? "—" : percent.format(n));
