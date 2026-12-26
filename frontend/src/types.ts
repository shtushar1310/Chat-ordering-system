export type OrderStatus = "placed" | "shipped" | "delivered" | "cancelled";

export interface Order {
  id: number;
  item: string;
  quantity: number;
  status: OrderStatus;
}

export interface ApiErrorShape {
  error: {
    code: string;
    message: string;
  };
}

export interface ChatResponse {
  reply: string;
  needs_approval: boolean;
}

export interface ApproveResponse {
  reply: string;
}
