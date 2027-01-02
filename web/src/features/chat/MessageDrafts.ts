// In-memory only. Each edit has an identity, even if two edits have the
// same text. A delayed acknowledgement belongs to exactly one edit.
export class MessageDrafts {
  private entries = new Map<string, { text: string }>();
  private listeners = new Set<() => void>();

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  read(key: string) {
    return this.entries.get(key)?.text ?? "";
  }

  edit(key: string, text: string) {
    if (text) this.entries.set(key, { text });
    else this.entries.delete(key);
    this.notify();
  }

  onDelivery(key: string) {
    const sent = this.entries.get(key);
    return () => {
      if (sent && this.entries.get(key) === sent) this.edit(key, "");
    };
  }

  clear() {
    this.entries.clear();
    this.notify();
  }

  private notify() {
    for (const listener of this.listeners) listener();
  }
}
