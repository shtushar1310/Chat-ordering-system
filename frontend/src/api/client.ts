import type {
  ApiErrorShape,
  ApproveResponse,
  ChatResponse,
  Order,
} from "../types";

const apiBaseUrl = (
  import.meta.env.VITE_API_URL || "http://localhost:8000"
).replace(/\/$/, "");
const agentBaseUrl = (
  import.meta.env.VITE_AGENT_URL || "http://localhost:8001"
).replace(/\/$/, "");

async function parseErrorMessage(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as Partial<ApiErrorShape>;
    if (data.error?.message) {
      return data.error.message;
    }
  } catch {
    // Fall back to status code message when response is not JSON.
  }
  return `Request failed with status ${response.status}`;
}

export async function fetchOrders(): Promise<Order[]> {
  const response = await fetch(`${apiBaseUrl}/orders`);
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return (await response.json()) as Order[];
}

export async function sendChatMessage(
  message: string,
  threadId: string,
): Promise<ChatResponse> {
  const response = await fetch(`${agentBaseUrl}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, thread_id: threadId }),
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return (await response.json()) as ChatResponse;
}

export async function approveCancellation(
  threadId: string,
  approved: boolean,
): Promise<ApproveResponse> {
  const response = await fetch(`${agentBaseUrl}/chat/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ thread_id: threadId, approved }),
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return (await response.json()) as ApproveResponse;
}
