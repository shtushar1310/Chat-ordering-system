import { useState } from "react";
import { ChatPanel } from "./features/chat/ChatPanel";
import { OrderList } from "./features/orders/OrderList";

export function App() {
  const [refreshToken, setRefreshToken] = useState(0);

  return (
    <main className="layout">
      <header className="app-header">
        <h1>Order Agent</h1>
        <p className="muted">Create, track, and cancel orders through chat.</p>
      </header>
      <div className="grid">
        <ChatPanel onOrderChanged={() => setRefreshToken((n) => n + 1)} />
        <OrderList refreshToken={refreshToken} />
      </div>
    </main>
  );
}

export default App;
