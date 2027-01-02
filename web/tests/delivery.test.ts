import { expect, test } from "vitest";
import { confirmsDelivery } from "../src/features/chat/delivery";

const question = { role: "user", text: "Is it available in London?" };
const answer = { role: "assistant", text: "Check the seller." };
const thread = {
  id: "coffee",
  name: "Coffee",
  updated: "2026-01-01T00:00:00Z",
  file: null,
  messages: [question, answer],
};
const before = { revision: 8, chats: [thread] };
const repeated = [...thread.messages, question, answer];

function followUp(messages: typeof thread.messages, revision = 9) {
  return confirmsDelivery(before, thread.id, question.text, {
    chat: thread.id,
    state: { revision, chats: [{ ...thread, messages }] },
  });
}

test("a repeated question requires another turn and a newer revision", () => {
  expect(followUp(repeated)).toBe(true);
  expect(followUp(repeated, before.revision)).toBe(false);
  expect(followUp(thread.messages)).toBe(false);
});

test("an unrelated append, rewritten history or missing reply cannot confirm delivery", () => {
  const different = { ...question, text: "Another question" };
  expect(followUp([...thread.messages, different, answer])).toBe(false);
  expect(followUp([different, answer, question, answer])).toBe(false);
  expect(followUp([...thread.messages, question])).toBe(false);
  expect(followUp([...thread.messages, question, question])).toBe(false);
});

test("a new conversation needs a new chat ID containing the submitted turn", () => {
  const response = { chat: thread.id, state: { revision: 9, chats: [thread] } };
  expect(confirmsDelivery(before, null, question.text, response)).toBe(false);
  const empty = { revision: 8, chats: [] };
  expect(confirmsDelivery(empty, null, question.text, response)).toBe(true);
  expect(confirmsDelivery(empty, null, "Different", response)).toBe(false);
});
