import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { App } from "../src/App";
import { AGENT_URL, API_URL } from "../src/mocks/handlers";
import { server } from "./setup";

describe("Order Agent frontend", () => {
  it("FE-01: shows orders when the order list loads", async () => {
    render(<App />);
    expect(await screen.findByText(/#1 Keyboard/)).toBeInTheDocument();
    expect(screen.getByText(/#2 Mouse/)).toBeInTheDocument();
  });

  it("FE-02: shows empty message when there are no orders", async () => {
    server.use(http.get(`${API_URL}/orders`, () => HttpResponse.json([])));
    render(<App />);
    expect(await screen.findByText("No orders yet.")).toBeInTheDocument();
  });

  it("FE-03: shows error message when API returns 500", async () => {
    server.use(
      http.get(`${API_URL}/orders`, () =>
        HttpResponse.json(
          { error: { code: "HTTP_500", message: "Internal server error" } },
          { status: 500 },
        ),
      ),
    );
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Internal server error",
    );
  });

  it("FE-04: sends a chat message and renders the reply", async () => {
    const user = userEvent.setup();
    render(<App />);
    await user.type(screen.getByLabelText("Message"), "Order 2 keyboards");
    await user.click(screen.getByRole("button", { name: "Send" }));

    expect(
      await screen.findByText("Order #1 placed for 2x Keyboard."),
    ).toBeInTheDocument();
  });

  it("FE-05: shows Approve and Reject buttons when reply needs approval", async () => {
    server.use(
      http.post(`${AGENT_URL}/chat`, () =>
        HttpResponse.json({
          reply: "Please confirm if you want to cancel order #1.",
          needs_approval: true,
        }),
      ),
    );
    const user = userEvent.setup();
    render(<App />);
    await user.type(screen.getByLabelText("Message"), "Cancel order 1");
    await user.click(screen.getByRole("button", { name: "Send" }));

    expect(
      await screen.findByRole("button", { name: "Approve" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Reject" })).toBeInTheDocument();
  });
});
