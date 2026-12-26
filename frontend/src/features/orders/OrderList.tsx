import { useCallback, useEffect, useState } from "react";
import { fetchOrders } from "../../api/client";
import type { Order } from "../../types";

interface OrderListProps {
  refreshToken: number;
}

export function OrderList({ refreshToken }: OrderListProps) {
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadOrders = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchOrders();
      setOrders(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load orders.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadOrders();
  }, [loadOrders, refreshToken]);

  return (
    <section className="panel" aria-labelledby="orders-heading">
      <div className="panel-header">
        <h2 id="orders-heading">Orders</h2>
        <button type="button" onClick={() => void loadOrders()} disabled={loading}>
          Refresh
        </button>
      </div>

      {loading && <p className="status">Loading orders...</p>}
      {!loading && error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {!loading && !error && orders.length === 0 && (
        <p className="status">No orders yet.</p>
      )}
      {!loading && !error && orders.length > 0 && (
        <ul className="order-list">
          {orders.map((order) => (
            <li key={order.id} className="order-item">
              <div>
                <strong>
                  #{order.id} {order.item}
                </strong>
                <span className="muted"> × {order.quantity}</span>
              </div>
              <span className={`badge badge-${order.status}`}>{order.status}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
