import json

import httpx
import respx
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app.agent import build_agent
from app.main import app, set_agent
from tests.conftest import FakeModel


def _make_client(scripted_messages: list[AIMessage]) -> TestClient:
    model = FakeModel(messages=iter(scripted_messages))
    set_agent(build_agent(model))
    return TestClient(app)


@respx.mock
def test_ai01_create_order_sends_expected_post_body() -> None:
    """AI-01: Scripted create_order call sends the expected POST /orders body."""
    route = respx.post("http://backend.test/orders").mock(
        return_value=httpx.Response(
            201,
            json={"id": 1, "item": "Book", "quantity": 2, "status": "placed"},
        )
    )
    client = _make_client(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "create_order",
                        "args": {"item": "Book", "quantity": 2},
                        "id": "call-1",
                    }
                ],
            ),
            AIMessage(content="Order #1 placed for 2x Book."),
        ]
    )

    response = client.post("/chat", json={"message": "Order 2 books", "thread_id": "t-1"})
    assert response.status_code == 200
    assert response.json() == {
        "reply": "Order #1 placed for 2x Book.",
        "needs_approval": False,
    }
    assert route.called
    assert json.loads(route.calls.last.request.content) == {"item": "Book", "quantity": 2}


@respx.mock
def test_ai02_backend_404_returns_readable_reply() -> None:
    """AI-02: Backend returning 404 produces a readable reply without crashing."""
    respx.get("http://backend.test/orders/999").mock(
        return_value=httpx.Response(
            404,
            json={"error": {"code": "HTTP_404", "message": "Order 999 not found"}},
        )
    )
    client = _make_client(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"name": "track_order", "args": {"order_id": 999}, "id": "call-2"}
                ],
            ),
            AIMessage(content="Sorry, I could not find order #999."),
        ]
    )

    response = client.post("/chat", json={"message": "Where is order 999?", "thread_id": "t-2"})
    assert response.status_code == 200
    body = response.json()
    assert body["needs_approval"] is False
    assert "999" in body["reply"]


@respx.mock
def test_ai03_cancel_requires_approval_before_calling_backend() -> None:
    """AI-03: Cancel request pauses for approval and does not call backend yet."""
    cancel_route = respx.post("http://backend.test/orders/5/cancel").mock(
        return_value=httpx.Response(
            200,
            json={"id": 5, "item": "Pen", "quantity": 1, "status": "cancelled"},
        )
    )
    client = _make_client(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"name": "cancel_order", "args": {"order_id": 5}, "id": "call-3"}
                ],
            ),
            AIMessage(content="Order #5 has been cancelled."),
        ]
    )

    response = client.post("/chat", json={"message": "Cancel order 5", "thread_id": "t-3"})
    assert response.status_code == 200
    assert response.json()["needs_approval"] is True
    assert not cancel_route.called

    approve_resp = client.post("/chat/approve", json={"thread_id": "t-3", "approved": True})
    assert approve_resp.status_code == 200
    assert approve_resp.json()["reply"] == "Order #5 has been cancelled."
    assert cancel_route.called


@respx.mock
def test_ai04_approval_rejected_does_not_cancel_order() -> None:
    """AI-04: Rejecting approval leaves the order uncancelled."""
    cancel_route = respx.post("http://backend.test/orders/8/cancel").mock(
        return_value=httpx.Response(
            200,
            json={"id": 8, "item": "Lamp", "quantity": 1, "status": "cancelled"},
        )
    )
    client = _make_client(
        [
            AIMessage(
                content="",
                tool_calls=[
                    {"name": "cancel_order", "args": {"order_id": 8}, "id": "call-4"}
                ],
            ),
            AIMessage(content="Okay, I did not cancel order #8."),
        ]
    )

    chat_resp = client.post("/chat", json={"message": "Cancel order 8", "thread_id": "t-4"})
    assert chat_resp.status_code == 200
    assert chat_resp.json()["needs_approval"] is True

    reject_resp = client.post("/chat/approve", json={"thread_id": "t-4", "approved": False})
    assert reject_resp.status_code == 200
    assert "not cancel" in reject_resp.json()["reply"].lower()
    assert not cancel_route.called

