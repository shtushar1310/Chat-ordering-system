import { useState, type FormEvent } from "react";
import { approveCancellation, sendChatMessage } from "../../api/client";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
}

interface ChatPanelProps {
  onOrderChanged: () => void;
}

const DEFAULT_THREAD_ID = "default-thread";

export function ChatPanel({ onOrderChanged }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsApproval, setNeedsApproval] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = input.trim();
    if (!trimmed) {
      return;
    }

    setError(null);
    setLoading(true);
    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), role: "user", text: trimmed },
    ]);
    setInput("");

    try {
      const result = await sendChatMessage(trimmed, DEFAULT_THREAD_ID);
      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), role: "assistant", text: result.reply },
      ]);
      setNeedsApproval(result.needs_approval);
      if (!result.needs_approval) {
        onOrderChanged();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send message.");
    } finally {
      setLoading(false);
    }
  }

  async function handleApproval(approved: boolean) {
    setError(null);
    setLoading(true);
    try {
      const result = await approveCancellation(DEFAULT_THREAD_ID, approved);
      setNeedsApproval(false);
      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), role: "assistant", text: result.reply },
      ]);
      onOrderChanged();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not submit approval.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="panel" aria-labelledby="chat-heading">
      <div className="panel-header">
        <h2 id="chat-heading">Order Assistant</h2>
      </div>

      <div className="chat-log" aria-live="polite">
        {messages.length === 0 && (
          <p className="status">Ask to create, track, or cancel an order.</p>
        )}
        {messages.map((msg) => (
          <div key={msg.id} className={`bubble bubble-${msg.role}`}>
            {msg.text}
          </div>
        ))}
        {loading && <p className="status">Thinking...</p>}
      </div>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {needsApproval && (
        <div className="approval-bar">
          <span>Approve cancellation?</span>
          <div className="approval-actions">
            <button
              type="button"
              className="btn-primary"
              disabled={loading}
              onClick={() => void handleApproval(true)}
            >
              Approve
            </button>
            <button
              type="button"
              disabled={loading}
              onClick={() => void handleApproval(false)}
            >
              Reject
            </button>
          </div>
        </div>
      )}

      <form className="chat-form" onSubmit={(event) => void handleSubmit(event)}>
        <label htmlFor="chat-input" className="sr-only">
          Message
        </label>
        <input
          id="chat-input"
          type="text"
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="e.g. Order 2 keyboards"
          disabled={loading}
        />
        <button type="submit" className="btn-primary" disabled={loading}>
          Send
        </button>
      </form>
    </section>
  );
}
