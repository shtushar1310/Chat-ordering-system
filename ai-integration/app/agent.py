from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from app.tools import ALL_TOOLS

SYSTEM_PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "system.txt"
SYSTEM_PROMPT = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8").strip()
MAX_STEPS = 10


@dataclass
class ThreadState:
    messages: list[BaseMessage] = field(default_factory=list)
    pending_cancel: dict[str, Any] | None = None


class LangChainOrderAgent:
    """Order agent loop built with pure LangChain (no LangGraph)."""

    def __init__(self, model: BaseChatModel, max_steps: int = MAX_STEPS) -> None:
        self.model = model.bind_tools(ALL_TOOLS)
        self.tools_by_name = {tool.name: tool for tool in ALL_TOOLS}
        self.max_steps = max_steps
        self._threads: dict[str, ThreadState] = {}

    def _get_thread(self, thread_id: str) -> ThreadState:
        if thread_id not in self._threads:
            self._threads[thread_id] = ThreadState()
        return self._threads[thread_id]

    def _invoke_tool(self, tool_call: dict[str, Any]) -> ToolMessage:
        tool_name = tool_call["name"]
        tool_args = tool_call.get("args", {})
        tool_fn = self.tools_by_name.get(tool_name)
        if tool_fn is None:
            content = f"Unknown tool: {tool_name}"
        else:
            content = str(tool_fn.invoke(tool_args))
        return ToolMessage(content=content, tool_call_id=tool_call["id"])

    def _continue_loop(self, state: ThreadState) -> dict[str, Any]:
        for _ in range(self.max_steps):
            response = self.model.invoke([SystemMessage(content=SYSTEM_PROMPT), *state.messages])
            if not isinstance(response, AIMessage):
                response = AIMessage(content=str(response))
            state.messages.append(response)

            if not response.tool_calls:
                return {"reply": str(response.content), "needs_approval": False}

            for tool_call in response.tool_calls:
                if tool_call.get("name") == "cancel_order":
                    state.pending_cancel = tool_call
                    order_id = tool_call.get("args", {}).get("order_id", "?")
                    return {
                        "reply": f"Please confirm if you want to cancel order #{order_id}.",
                        "needs_approval": True,
                    }
                state.messages.append(self._invoke_tool(tool_call))

        return {
            "reply": "Reached the maximum number of tool steps without finishing.",
            "needs_approval": False,
        }

    def chat(self, thread_id: str, message: str) -> dict[str, Any]:
        state = self._get_thread(thread_id)
        state.messages.append(HumanMessage(content=message))
        return self._continue_loop(state)

    def approve(self, thread_id: str, approved: bool) -> dict[str, Any]:
        state = self._get_thread(thread_id)
        cancel_tc = state.pending_cancel
        if cancel_tc is None:
            return {"reply": "No cancellation is currently waiting for approval."}

        state.pending_cancel = None
        if not approved:
            state.messages.append(
                ToolMessage(
                    content="Cancellation rejected by user. Order was not cancelled.",
                    tool_call_id=cancel_tc["id"],
                )
            )
            result = self._continue_loop(state)
            return {
                "reply": result["reply"] or "Cancellation cancelled; your order was not changed."
            }

        state.messages.append(self._invoke_tool(cancel_tc))
        result = self._continue_loop(state)
        return {"reply": result["reply"]}


def build_agent(model: BaseChatModel) -> LangChainOrderAgent:
    """Build a pure LangChain order agent with human approval before cancel_order."""
    return LangChainOrderAgent(model)


def run_chat(agent: LangChainOrderAgent, thread_id: str, message: str) -> dict[str, Any]:
    """Run a chat turn, pausing before cancel_order for human approval."""
    return agent.chat(thread_id=thread_id, message=message)


def run_approval(agent: LangChainOrderAgent, thread_id: str, approved: bool) -> dict[str, Any]:
    """Approve or reject a pending cancel_order tool call."""
    return agent.approve(thread_id=thread_id, approved=approved)

