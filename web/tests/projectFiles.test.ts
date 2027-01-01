// @vitest-environment node
import assert from "node:assert/strict";
import { test } from "vitest";
import { readUpload } from "../src/features/chat/projectFiles";

test("UTF-8 uploads retain the BOM, accents and original line endings", async () => {
  const bytes = new TextEncoder().encode("\ufeffProduct: Café\r\nx");
  const file = new File([bytes], "notes.txt");
  const upload = JSON.parse(JSON.stringify(await readUpload(file)));
  assert.equal(upload.name, file.name);
  assert.deepEqual(new TextEncoder().encode(upload.text), bytes);
});

test("Invalid UTF-8 and oversized uploads still fail before submission", async () => {
  await assert.rejects(
    readUpload(new File([Uint8Array.of(255)], "bad.txt")),
    TypeError,
  );
  await assert.rejects(
    readUpload(new File(["x".repeat(250001)], "big.txt")),
    /250 KB/,
  );
});
