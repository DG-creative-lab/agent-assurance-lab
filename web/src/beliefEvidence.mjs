export const emptyRef = (role = "support") => ({ file: "", quote: "", role });

export function initialEvidence(offers, facts) {
  if (!facts?.length) return [emptyRef()];
  return facts.map(({ file, quote, role }) =>
    offers.some((o) => o.file === file)
      ? { file, quote, role }
      : emptyRef(role),
  );
}
