import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
const files = execFileSync(
  "git",
  ["ls-files", "--cached", "--others", "--exclude-standard", "-z"],
  { encoding: "utf8" },
);
for (const path of files.split("\0")) {
  if (!path || !existsSync(path) || path === "eslint.config.mjs") continue;
  if (/\.[cm]?jsx?$/.test(path))
    throw Error("Use TypeScript for maintained frontend code in " + path);
  if (/\.tsx?$/.test(path) && path.startsWith("src/")) {
    const text = readFileSync(path, "utf8");
    if (/@ts-(ignore|nocheck)|as unknown as/.test(text))
      throw Error("Unchecked source in " + path);
    if (path !== "src/shared/api.ts" && /\bfetch\s*\(/.test(text))
      throw Error("Use the validated API client in " + path);
  }
}
