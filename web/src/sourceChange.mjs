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
