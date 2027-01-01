export function entries<T extends object>(labels: T) {
  return Object.keys(labels)
    .filter((k): k is keyof T & string => Object.hasOwn(labels, k))
    .map((k) => [k, labels[k]] as const);
}
