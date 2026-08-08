"""
Chat-driven task management — the "smart Desk".

Instead of a UI form, the founder just says it in chat ("remind me to renegotiate
Xpressbees rates", "have the media buyer audit Meta every Monday") and the Chief-of-Staff
chat agent manages their task board through tools. This borrows the deepagents philosophy —
the agent's planning surface IS the founder's task board — implemented natively on the
Anthropic SDK (no LangChain) since our employees are API-callers, not sandbox-needers.

This module owns the tool schemas + a deterministic executor. The tool-use loop that wires
them into the streaming chat lives in service/chat/routes.py.
"""

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from service.agents.store import (
    create_task,
    assign_task,
    update_task_status,
    list_tasks,
)

# Employees a task can be delegated to (keys match the task engine's created_by/assignee).
VALID_ASSIGNEES = {
    "attribution_analyst",
    "media_buyer",
    "logistics",
    "store_cro",
    "channels",  # Marketplace (Amazon/Flipkart) + Q-commerce (Blinkit/Zepto)
    "retention",
    "brand_strategist",  # also owns outward market research (Market Scout)
}

# Anthropic tool schemas exposed to the chat model.
TASK_TOOLS = [
    {
        "name": "create_task",
        "description": (
            "Add a task to the founder's Desk (their shared to-do board). Use when the "
            "founder asks you to remember, track, do, delegate, or schedule something — "
            "e.g. 'remind me to…', 'add a task…', 'have the media buyer…', 'every Monday…'. "
            "Delegate by setting `assignee`. Make it recurring/deferred with `schedule`."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Short imperative title, e.g. 'Renegotiate Xpressbees rates'."},
                "detail": {"type": "string", "description": "Optional extra context."},
                "assignee": {
                    "type": "string",
                    "enum": sorted(VALID_ASSIGNEES),
                    "description": "Employee to delegate to. Omit for the founder's own to-do.",
                },
                "schedule": {
                    "type": "string",
                    "description": "Natural-language recurrence/when, e.g. 'every Monday', 'tomorrow 9am'. Omit for a one-off.",
                },
                "severity": {
                    "type": "string",
                    "enum": ["critical", "warning", "info"],
                    "description": "Optional priority.",
                },
            },
            "required": ["title"],
        },
    },
    {
        "name": "list_open_tasks",
        "description": "List the founder's open tasks (to reference, delegate, or complete one). Call this before assign_task/complete_task so you have the task id.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "assign_task",
        "description": "Delegate an existing task to an employee (or hand it back to the founder with assignee=null). Needs the task_id from list_open_tasks.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "assignee": {
                    "type": ["string", "null"],
                    "enum": sorted(VALID_ASSIGNEES) + [None],
                    "description": "Employee key, or null to hand back to the founder.",
                },
            },
            "required": ["task_id", "assignee"],
        },
    },
    {
        "name": "complete_task",
        "description": "Mark a task done (status='done') or drop it (status='dismissed'). Needs the task_id from list_open_tasks.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "status": {"type": "string", "enum": ["done", "dismissed"]},
            },
            "required": ["task_id", "status"],
        },
    },
]

# Appended to the chat system prompt so the model knows the board exists and stays restrained.
TASK_TOOL_GUIDANCE = (
    "You also manage the founder's Desk — their shared task board. When (and only when) the "
    "founder clearly asks you to remember, track, do, delegate, or schedule something, use the "
    "task tools. Don't create tasks for questions you can just answer, and never invent tasks the "
    "founder didn't ask for. After acting, confirm in one short line what you added and where it "
    "landed (e.g. 'Added to your Desk, assigned to the Media Buyer, every Monday')."
)


async def run_task_tool(
    db: AsyncSession, brand_id: str, name: str, tool_input: dict
) -> tuple[str, Optional[dict]]:
    """Execute one task tool. Returns (result_text_for_model, action_summary_for_UI|None).

    Deterministic — no LLM. Errors are returned as strings so the model can recover
    rather than the whole chat turn crashing.
    """
    try:
        if name == "create_task":
            assignee = tool_input.get("assignee")
            if assignee and assignee not in VALID_ASSIGNEES:
                return (f"error: unknown assignee '{assignee}'", None)
            task = await create_task(
                db,
                brand_id,
                title=tool_input["title"],
                detail=tool_input.get("detail"),
                assignee=assignee,
                severity=tool_input.get("severity"),
                schedule=tool_input.get("schedule"),
            )
            summary = {
                "action": "created",
                "title": task.title,
                "assignee": task.assignee,
                "schedule": (task.payload or {}).get("schedule"),
            }
            where = f" · assigned to {task.assignee.replace('_', ' ')}" if task.assignee else ""
            when = f" · {summary['schedule']}" if summary["schedule"] else ""
            return (f"created task '{task.title}'{where}{when} (id={task.id})", summary)

        if name == "list_open_tasks":
            tasks = await list_tasks(db, brand_id, include_closed=False)
            if not tasks:
                return ("no open tasks", None)
            lines = [
                f"- {t.id}: {t.title}"
                f"{' [assignee=' + t.assignee + ']' if t.assignee else ''}"
                f" (status={t.status}, by={t.created_by})"
                for t in tasks
            ]
            return ("open tasks:\n" + "\n".join(lines), None)

        if name == "assign_task":
            assignee = tool_input.get("assignee")
            if assignee and assignee not in VALID_ASSIGNEES:
                return (f"error: unknown assignee '{assignee}'", None)
            task = await assign_task(db, tool_input["task_id"], brand_id, assignee)
            if task is None:
                return ("error: task not found", None)
            return (
                f"reassigned '{task.title}' to {task.assignee or 'founder'}",
                {"action": "assigned", "title": task.title, "assignee": task.assignee},
            )

        if name == "complete_task":
            status = tool_input["status"]
            task = await update_task_status(db, tool_input["task_id"], brand_id, status)
            if task is None:
                return ("error: task not found", None)
            return (
                f"marked '{task.title}' {status}",
                {"action": status, "title": task.title},
            )

        return (f"error: unknown tool '{name}'", None)
    except Exception as e:  # never crash the chat turn on a tool error
        return (f"error: {e}", None)
