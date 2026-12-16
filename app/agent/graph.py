"""LangGraph helpdesk agent.

    START -> input_guard --(blocked)--> END
                 |
                 v
              retrieve                 (always-on RAG: top policy passages for the question)
                 |
                 v
              agent <---> tools        (ReAct loop: more RAG searches + MCP HR-database tools)
                 |
                 v
              verify  --(claimed an action it never took)--> agent   (one self-correction pass)
                 |
                 v
            output_guard -> END

Text and voice requests both go through this same graph, so they share the same guardrails.
"""

from __future__ import annotations

import asyncio
import logging
import re
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Annotated, Any, AsyncIterator, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import Command

from app.agent.prompts import system_prompt
from app.agent.tools import mcp_connections, search_policies, tool_output_to_text
from app.config import get_settings
from app.guardrails.guard import check_input, check_output
from app.guardrails.pii import redact
from app.llm import get_chat_model

log = logging.getLogger(__name__)

MAX_STEPS = 6
HISTORY_TURNS = 3
NOT_FOUND = "NO_RELEVANT_POLICY_FOUND: the policy documents do not cover this. Tell the user you could not find it."


class HelpdeskState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    user_input: str
    guard: dict
    sources: list[dict]
    tools_used: list[str]
    steps: int
    blocked: bool
    answer: str
    context: str
    verified: bool
    extra_hint: str


EMPLOYEE_ID = re.compile(r"\bE\d{3}\b", re.I)
TICKET_REQUEST = re.compile(r"\b(raise|create|open|log|file|submit|book)\b.{0,30}\b(ticket|request|complaint)\b", re.I)
CLAIMED_TICKET = re.compile(r"(ticket (has been|was|is) (created|raised|logged|opened|submitted)|i'?ve (created|raised|logged|opened) (a|the|your) ticket|TCK-\d+)", re.I)
DB_TOOLS = {"get_leave_balance", "list_leave_requests", "get_employee_profile", "find_employee",
            "get_assigned_assets", "list_tickets", "create_ticket"}


def _hints(state: "HelpdeskState") -> list[str]:
    """Deterministic nudges derived from the user's message; they make tool use reliable on small models."""
    question = str(state["messages"][-1].content) if state.get("messages") else ""
    human = next((m for m in reversed(state.get("messages", [])) if isinstance(m, HumanMessage)), None)
    question = str(human.content) if human else question
    used = set(state.get("tools_used", []))
    hints = []
    ids = sorted({m.upper() for m in EMPLOYEE_ID.findall(question)})
    if ids and not used & DB_TOOLS:
        hints.append(f"The user's message mentions employee ID {', '.join(ids)}. The policy passages do not contain "
                     "individual records: call the HR database tools for this employee before answering.")
    if TICKET_REQUEST.search(question) and "create_ticket" not in used:
        hints.append("The user asked for a ticket. Call create_ticket (it needs the employee ID; ask for it if the "
                     "user did not give one) and give the user the ticket reference it returns. Never claim a "
                     "ticket exists unless create_ticket returned it.")
    if state.get("extra_hint"):
        hints.append(state["extra_hint"])
    return hints


def _recent_history(messages: list[BaseMessage]) -> list[BaseMessage]:
    """Keep the last few user turns so the prompt stays small (and never starts with an orphan ToolMessage)."""
    human_idx = [i for i, m in enumerate(messages) if isinstance(m, HumanMessage)]
    start = human_idx[-HISTORY_TURNS] if len(human_idx) >= HISTORY_TURNS else 0
    return messages[start:]


def build_graph(tools: list, checkpointer=None):
    tools_by_name = {t.name: t for t in tools}

    async def input_guard(state: HelpdeskState) -> dict:
        result = await asyncio.to_thread(check_input, state["user_input"])
        guard = {
            "allowed": result.allowed,
            "category": result.category,
            "reason": result.reason,
            "pii_redacted": result.pii_found,
            "injection_rules": result.injection_rules,
        }
        base = {"guard": guard, "sources": [], "tools_used": [], "steps": 0, "context": "", "verified": False,
                "extra_hint": ""}
        if not result.allowed:
            # Blocked input is never added to the conversation history.
            return base | {"blocked": True, "answer": result.response}
        return base | {"blocked": False, "messages": [HumanMessage(result.text)]}

    async def retrieve(state: HelpdeskState) -> dict:
        """Always-on retrieval: search the policies with the user's question before the model runs.
        Small local models often skip the search tool and answer from memory; pre-fetching guarantees every
        answer can be grounded. The passages go into this turn's context only (not the chat history), and the
        model can still call search_policies again with a better query."""
        question = state["messages"][-1].content
        sources: list[dict] = []
        try:
            passages = await asyncio.to_thread(search_policies.invoke, {"query": question})
        except Exception as exc:
            log.warning("prefetch retrieval failed: %s", exc)
            return {"context": ""}
        context = redact(_format_passages(passages, sources)).text
        return {"context": context, "sources": sources, "tools_used": ["search_policies"]}

    async def agent(state: HelpdeskState) -> dict:
        model = get_chat_model().bind_tools(tools)
        history = _recent_history(state["messages"])
        system = system_prompt() + "\n\nPolicy passages retrieved for the user's latest question:\n" + (
            state.get("context") or NOT_FOUND
        )
        for hint in _hints(state):
            system += "\n\nNOTE: " + hint
        response = await model.ainvoke([SystemMessage(system), *history])
        return {"messages": [response], "steps": state.get("steps", 0) + 1}

    async def verify(state: HelpdeskState) -> Command:
        """Catch claimed-but-not-performed actions (e.g. "ticket created" with no create_ticket call) and give the
        model one chance to actually do it or correct itself."""
        last = state["messages"][-1]
        text = str(getattr(last, "content", ""))
        if (
            not state.get("verified")
            and "create_ticket" not in state.get("tools_used", [])
            and CLAIMED_TICKET.search(text)
            and state.get("steps", 0) < MAX_STEPS
        ):
            return Command(goto="agent", update={
                "verified": True,
                "extra_hint": "Your previous draft said a ticket was created, but you never called create_ticket, "
                              "so no ticket exists. Call create_ticket now, or tell the user no ticket was created.",
            })
        return Command(goto="output_guard")

    async def run_tools(state: HelpdeskState) -> dict:
        last: AIMessage = state["messages"][-1]
        sources = list(state.get("sources", []))
        tools_used = list(state.get("tools_used", []))
        out: list[ToolMessage] = []
        for call in last.tool_calls:
            name, args = call["name"], call.get("args", {})
            tools_used.append(name)
            tool = tools_by_name.get(name)
            if tool is None:
                content = f"ERROR: unknown tool {name}"
            else:
                try:
                    result = await tool.ainvoke(args)
                    if name == "search_policies":
                        content = _format_passages(result, sources)
                    else:
                        content = tool_output_to_text(result)
                        sources.append({"id": None, "source": f"HR database via MCP ({name})", "kind": "database"})
                except Exception as exc:  # surface tool errors to the model so it can recover
                    content = f"ERROR: {exc}"
            # Defence in depth: tool results are PII-redacted before the LLM sees them.
            out.append(ToolMessage(redact(content).text, tool_call_id=call["id"], name=name))
        return {"messages": out, "sources": sources, "tools_used": tools_used}

    async def output_guard(state: HelpdeskState) -> dict:
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and not last.tool_calls and last.content:
            text = str(last.content).strip()
        else:
            text = "Sorry, I couldn't complete that request. Would you like me to raise a helpdesk ticket instead?"
        checked = check_output(text)
        used_sources = _select_sources(checked.text, state.get("sources", []))
        answer = checked.text
        if used_sources:
            answer += "\n\nSources:\n" + "\n".join(
                f"- [S{s['id']}] {s['source']}" if s.get("id") else f"- {s['source']}" for s in used_sources
            )
        guard = dict(state.get("guard", {}))
        guard["output_pii_redacted"] = checked.pii_found
        guard["output_blocked"] = checked.leaked_prompt
        update: dict[str, Any] = {"answer": answer, "guard": guard, "sources": used_sources}
        if isinstance(last, AIMessage) and last.id:
            update["messages"] = [AIMessage(id=last.id, content=checked.text)]  # store the redacted answer
        return update

    def route_after_guard(state: HelpdeskState) -> str:
        return END if state.get("blocked") else "retrieve"

    def route_after_agent(state: HelpdeskState) -> str:
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls and state.get("steps", 0) < MAX_STEPS:
            return "tools"
        return "verify"

    g = StateGraph(HelpdeskState)
    g.add_node("input_guard", input_guard)
    g.add_node("retrieve", retrieve)
    g.add_node("agent", agent)
    g.add_node("tools", run_tools)
    g.add_node("verify", verify)
    g.add_node("output_guard", output_guard)
    g.add_edge(START, "input_guard")
    g.add_conditional_edges("input_guard", route_after_guard, {"retrieve": "retrieve", END: END})
    g.add_edge("retrieve", "agent")
    g.add_conditional_edges("agent", route_after_agent, {"tools": "tools", "verify": "verify"})
    g.add_edge("tools", "agent")
    g.add_edge("output_guard", END)
    return g.compile(checkpointer=checkpointer)


def _format_passages(passages: list[dict], sources: list[dict]) -> str:
    if not passages:
        return NOT_FOUND
    blocks = []
    for p in passages:
        existing = next((s for s in sources if s.get("source") == p["source"]), None)
        if existing is None:
            existing = {"id": sum(1 for s in sources if s.get("id")) + 1, "source": p["source"],
                        "score": p["score"], "kind": "policy"}
            sources.append(existing)
        blocks.append(f'<document source_tag="[S{existing["id"]}]" title="{p["source"]}">\n{p["content"]}\n</document>')
    return "\n\n".join(blocks)


def _select_sources(answer: str, sources: list[dict]) -> list[dict]:
    """Show the policy sources the answer cites (or all retrieved ones if it cites none), plus database tools used."""
    bracketed = " ".join(re.findall(r"\[([^\]]*?S\d+[^\]]*)\]", answer))  # handles [S1] and [S1, S2]
    cited = {int(n) for n in re.findall(r"S(\d+)", bracketed)}
    policy = [s for s in sources if s.get("kind") == "policy"]
    if cited:
        policy = [s for s in policy if s["id"] in cited]
    elif re.search(r"(?i)could(?:n't| not) find|not (?:covered|mentioned|available)|no (?:information|policy)", answer):
        policy = []
    seen, db = set(), []
    for s in sources:
        if s.get("kind") == "database" and s["source"] not in seen:
            seen.add(s["source"])
            db.append(s)
    return policy + db


@dataclass
class AgentResult:
    answer: str
    blocked: bool
    guard: dict = field(default_factory=dict)
    sources: list[dict] = field(default_factory=list)
    tools_used: list[str] = field(default_factory=list)


class HelpdeskAgent:
    """Owns the MCP session and the compiled graph. Use `async with HelpdeskAgent.start() as agent`."""

    def __init__(self, graph):
        self.graph = graph

    @classmethod
    @asynccontextmanager
    async def start(cls) -> AsyncIterator["HelpdeskAgent"]:
        client = MultiServerMCPClient(mcp_connections())
        async with client.session("hr_db") as session:
            mcp_tools = await load_mcp_tools(session)
            log.info("Loaded %d MCP tools: %s", len(mcp_tools), [t.name for t in mcp_tools])
            yield cls(build_graph([search_policies, *mcp_tools], checkpointer=InMemorySaver()))

    async def ask(self, question: str, session_id: str = "default") -> AgentResult:
        state = await self.graph.ainvoke(
            {"user_input": question},
            config={"configurable": {"thread_id": session_id}, "recursion_limit": 25},
        )
        return AgentResult(
            answer=state.get("answer", ""),
            blocked=bool(state.get("blocked")),
            guard=state.get("guard", {}),
            sources=state.get("sources", []),
            tools_used=state.get("tools_used", []),
        )


def get_settings_summary() -> dict:
    s = get_settings()
    return {"llm_model": s.llm_model, "llm_base_url": s.llm_base_url, "embed_model": s.embed_model,
            "mcp_transport": s.mcp_transport, "stt_provider": s.stt_provider, "tts_provider": s.tts_provider}
