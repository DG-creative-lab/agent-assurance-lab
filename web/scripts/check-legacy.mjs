import { existsSync, readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";

const allowed = new Set(
  readFileSync(new URL("./legacy.txt", import.meta.url), "utf8")
    .trim()
    .split("\n"),
);
const files = execFileSync(
  "git",
  [
    "ls-files",
    "--cached",
    "--others",
    "--exclude-standard",
    "-z",
    "src",
    "tests",
    "e2e",
    "return.js",
  ],
  { encoding: "utf8" },
);
for (const path of files.split("\0")) {
  if (existsSync(path) && /\.[cm]?jsx?$/.test(path) && !allowed.delete(path)) {
    console.error(`Use TypeScript for new frontend code: ${path}`);
    process.exitCode = 1;
  }
}
for (const path of allowed) {
  console.error(`Remove migrated file from scripts/legacy.txt: ${path}`);
  process.exitCode = 1;
}
