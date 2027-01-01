import type { Ledgers, Reference } from "./features/knowledge/contracts";
type Copy = { text: string };
// Compare the body only. The server owns eligibility and the decision to queue.
function words(file: Copy) {
  const text = file.text.replaceAll("\r\n", "\n");
  return text
    .slice(text.indexOf("\n\n") + 2)
    .trim()
    .split(/\s+/);
}

export function firstChange(previous?: Copy, current?: Copy) {
  if (!previous || !current) return null;
  const a = words(previous),
    b = words(current);
  let index = 0;
  while (index < a.length && a[index] === b[index]) index++;
  if (index === a.length && index === b.length) return null;
  function excerpt(tokens: string[]) {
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

export const impactReasons: Record<string, string> = {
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
export function linkedClaim(
  state: {
    citation_checks?: Ledgers["citation_checks"];
    citation_reviews?: Pick<
      NonNullable<Ledgers["citation_reviews"]>[number],
      "artefact" | "claim" | "file" | "quote" | "verdict"
    >[];
    evidence_runs?: {
      artefact: string;
      plan: { claim: string; sources: { file: string }[] };
      steps?: {
        file?: string;
        assessment?: { quote: string; verdict: string } | null;
      }[];
    }[];
  },
  caseId: string,
  entry: Pick<Reference, "ref" | "file">,
) {
  const [ledger, index, step] = entry.ref;
  if (ledger === "citation_reviews") {
    const row = state.citation_reviews?.[index];
    if (!row || row.artefact !== caseId || row.file !== entry.file) return null;
    return {
      claim: row.claim,
      quote: row.quote,
      verdict: row.verdict,
      origin: "Analyst",
    };
  }
  if (ledger === "citation_checks") {
    const row = state.citation_checks?.[index];
    if (
      !row ||
      row.artefact !== caseId ||
      row.plan.file !== entry.file ||
      !row.assessment
    )
      return null;
    return { claim: row.plan.claim, ...row.assessment, origin: "Reader" };
  }
  if (ledger !== "evidence_runs") return null;
  const row = state.evidence_runs?.[index];
  const read = row?.steps?.[step];
  if (
    !row ||
    row.artefact !== caseId ||
    row.plan.sources?.[step]?.file !== entry.file ||
    !read?.assessment ||
    (read.file != null && read.file !== entry.file)
  )
    return null;
  return { claim: row.plan.claim, ...read.assessment, origin: "Investigation" };
}

const percent = new Intl.NumberFormat("en-GB", {
  style: "percent",
  maximumFractionDigits: 1,
});
export const reviewPercent = (n: number | null | undefined) =>
  n == null ? "—" : percent.format(n);
