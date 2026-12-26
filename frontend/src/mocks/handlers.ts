import { http, HttpResponse } from "msw";
import type { Order } from "../types";

export const API_URL = (
  import.meta.env.VITE_API_URL || "http://localhost:8000"
).replace(/\/$/, "");
export const AGENT_URL = (
  import.meta.env.VITE_AGENT_URL || "http://localhost:8001"
).replace(/\/$/, "");

export const sampleOrders: Order[] = [
  { id: 1, item: "Keyboard", quantity: 2, status: "placed" },
  { id: 2, item: "Mouse", quantity: 1, status: "shipped" },
];

export const handlers = [
  http.get(`${API_URL}/orders`, () => HttpResponse.json(sampleOrders)),
  http.post(`${AGENT_URL}/chat`, () =>
    HttpResponse.json({
      reply: "Order #1 placed for 2x Keyboard.",
      needs_approval: false,
    }),
  ),
  http.post(`${AGENT_URL}/chat/approve`, () =>
    HttpResponse.json({
      reply: "Order #1 has been cancelled.",
    }),
  ),
];
