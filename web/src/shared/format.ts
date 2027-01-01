export const money = (value: unknown, currency: string) =>
  new Intl.NumberFormat("en-GB", { style: "currency", currency }).format(
    Number(value),
  );
export const date = (value: string) =>
  new Date(value + "T12:00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
export function siteLabel(url: string) {
  try {
    return new URL(url).hostname;
  } catch {
    return "Source link";
  }
}
export const state = (v: unknown, yes: string, no: string) =>
  v == null ? "Unknown" : v ? yes : no;
export const id = (n: number) => String(n + 1).padStart(2, "0");
export function save(name: string, type: string, text: string) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 500);
}
export const fileData = async (file: File): Promise<unknown> => {
  if (!file || file.size > 1900000)
    throw Error("Choose a JSON export under 1.9 MB.");
  try {
    return JSON.parse(await file.text());
  } catch {
    throw Error("Choose a valid JSON export.");
  }
};
