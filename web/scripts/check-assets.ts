import { readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import * as z from "zod/mini";

const dist = "dist";
const paths = z.optional(z.array(z.string()));
const manifest = z
  .record(
    z.string(),
    z.object({
      file: z.string(),
      imports: paths,
      css: paths,
      dynamicImports: paths,
    }),
  )
  .parse(JSON.parse(readFileSync(join(dist, ".vite/manifest.json"), "utf8")));
const html = readFileSync(join(dist, "index.html"), "utf8");
const initial = new Set<string>();
const visited = new Set<string>();
function include(key: string) {
  if (visited.has(key)) return;
  const chunk = manifest[key];
  if (!chunk) throw Error("Unresolved Vite import " + key);
  visited.add(key);
  initial.add(chunk.file);
  for (const file of chunk.css ?? []) initial.add(file);
  for (const name of chunk.imports ?? []) include(name);
}
include("index.html");
for (const [, file] of html.matchAll(
  /(?:src|href)="\/(assets\/[^"]+\.(?:js|css))"/g,
)) {
  if (file) initial.add(file);
}
const lab = manifest["src/EvaluationLab.tsx"];
if (!lab || initial.has(lab.file))
  throw Error("The Lab must stay outside chat startup");
for (const [extension, budget] of [
  ["js", 500000],
  ["css", 50000],
] as const) {
  const files = [...initial].filter((f) => f.endsWith("." + extension));
  const size = files.reduce(
    (sum, file) => sum + statSync(join(dist, file)).size,
    0,
  );
  console.log(extension, size, "bytes", files);
  if (!size || size > budget)
    throw Error("Initial " + extension + " budget exceeded or missing");
}
