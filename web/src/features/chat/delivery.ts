import type { LibraryState } from "./contracts";

type ConversationState = Pick<LibraryState, "revision" | "chats">;

// Both Rules and live sends append one user turn and one assistant reply.
// Match the append position so an older occurrence of the same text cannot
// confirm a repeated question.
export function confirmsDelivery(
  before: ConversationState,
  chatId: string | null,
  text: string,
  { chat, state }: { chat: string | null; state: ConversationState },
) {
  if (!chat || state.revision <= before.revision) return false;
  const previous = before.chats.find((item) => item.id === chat);
  if (chatId === null) {
    if (previous) return false;
  } else if (chat !== chatId || !previous) return false;

  const history = previous?.messages ?? [];
  const messages = state.chats.find((item) => item.id === chat)?.messages;
  if (!messages || messages.length !== history.length + 2) return false;

  const submitted = messages[history.length];
  return (
    submitted?.role === "user" &&
    submitted.text === text &&
    messages[history.length + 1]?.role === "assistant" &&
    history.every(
      (item, index) =>
        item.role === messages[index]?.role &&
        item.text === messages[index]?.text,
    )
  );
}
