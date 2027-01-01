import * as z from "zod/mini";
export const s = z.string(),
  n = z.number(),
  b = z.boolean();
export const rate = n.check(z.minimum(0), z.maximum(1));
export const obj = z.object,
  list = z.array,
  nullable = z.nullable,
  optional = z.optional;
export const dict = <T extends z.ZodMiniType>(schema: T) => z.record(s, schema);

// A missing join is an incomplete recording. Let the study boundary hide the entire result.
export function present<T>(value: T | undefined | null): T {
  if (value == null) throw Error("Recording incomplete");
  return value;
}
export function sameMembers<T>(left: T[], right: T[]) {
  const expected = new Set(left);
  return (
    expected.size > 0 &&
    expected.size === left.length &&
    left.length === right.length &&
    new Set(right).size === right.length &&
    right.every((id) => expected.has(id))
  );
}
export function entries<T extends object>(labels: T) {
  return Object.keys(labels)
    .filter((k): k is keyof T & string => Object.hasOwn(labels, k))
    .map((k) => [k, labels[k]] as const);
}
