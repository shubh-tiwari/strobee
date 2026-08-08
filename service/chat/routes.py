"""
Chat API routes — SSE streaming chat, conversation CRUD, snapshot endpoint.
Now uses JWT auth and reads credentials from DB.
Includes: rate limiting, model routing, precomputed cache, common question cache.
"""

import json
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import StreamingResponse
from anthropic import AsyncAnthropic
from sqlalchemy.ext.asyncio import AsyncSession

from service.config import get_settings
from service.database import get_db
from service.auth.deps import get_current_brand
from service.cache import get_redis
from service.chat.models import ChatRequest, BrandSnapshot, UnifiedSnapshot, DerivedMetrics, Alert
from service.chat.aggregator import fetch_unified_snapshot, load_prev_unified_snapshot
from service.chat.metrics import compute_derived_metrics
from service.chat.recommendations import generate_alerts
from service.chat.prompts import build_cached_system
from service.chat.ratelimit import check_chat_limit
from service.chat.router import pick_model
from service.chat.question_cache import classify_question, generate_cached_answer
from service.chat.task_tools import TASK_TOOLS, TASK_TOOL_GUIDANCE, run_task_tool
from service.db.crud import (
    get_brand_by_id,
    get_or_create_conversation,
    save_conversation_messages,
    list_conversations,
    delete_conversation,
)

router = APIRouter()


# ─── Main Chat Endpoint (SSE Streaming) ─────────────────────────────────────


@router.post("/chat")
async def chat(
    req: ChatRequest,
    brand_id: str = Depends(check_chat_limit),
    db: AsyncSession = Depends(get_db),
):
    """
    Main chat endpoint with SSE streaming.

    Pipeline:
    1. Load conversation history from DB
    2. Try precomputed cache, else fetch live data
    3. Try common question cache (skip LLM if hit)
    4. Pick model (Haiku vs Sonnet based on plan + query)
    5. Stream Claude response via SSE
    6. Save conversation to DB
    """

    async def stream():
        settings = get_settings()
        anthropic = AsyncAnthropic(api_key=settings.anthropic_api_key)

        # 1. Load/create conversation
        conv = await get_or_create_conversation(db, brand_id, req.conversation_id)

        # Send conversation_id as first event
        yield f"data: {json.dumps({'type': 'conversation_id', 'id': str(conv.id)})}\n\n"

        # 2. Try precomputed cache first, fallback to live computation
        snapshot, metrics, alerts = await _get_snapshot_and_metrics(brand_id, req.days, db)

        # Send alerts as metadata
        if alerts:
            yield f"data: {json.dumps({'type': 'alerts', 'count': len(alerts), 'critical': sum(1 for a in alerts if a.severity == 'critical')})}\n\n"

        # 3. Try common question cache (brand passed for category-aware thresholds)
        question_category = classify_question(req.message)
        if question_category:
            cached_brand = await get_brand_by_id(db, brand_id)
            cached_answer = generate_cached_answer(
                question_category, metrics, alerts, snapshot, brand=cached_brand
            )
            if cached_answer:
                yield f"data: {json.dumps({'type': 'model', 'model': 'cache'})}\n\n"
                yield f"data: {json.dumps({'type': 'text', 'content': cached_answer})}\n\n"

                # Save conversation
                now = datetime.now(timezone.utc).isoformat()
                messages = list(conv.messages or [])
                messages.append({"role": "user", "content": req.message, "timestamp": now})
                messages.append({"role": "assistant", "content": cached_answer, "timestamp": now})
                await save_conversation_messages(db, str(conv.id), messages)

                yield f"data: {json.dumps({'type': 'done'})}\n\n"
                return

        # 4. Pick model based on plan + query complexity
        brand = await get_brand_by_id(db, brand_id)
        model = pick_model(req.message, brand.plan or "free", settings)
        yield f"data: {json.dumps({'type': 'model', 'model': model})}\n\n"

        # 5. Build system prompt as cached blocks — the large stable grounded prefix
        # is prompt-cached so multi-turn conversations don't re-bill it every turn.
        prompt_brand = await get_brand_by_id(db, brand_id)
        system_blocks = build_cached_system(snapshot, metrics, alerts, brand=prompt_brand)
        # Give the chat agent the founder's task board as a planning surface.
        system_blocks = system_blocks + [{"type": "text", "text": TASK_TOOL_GUIDANCE}]

        # Prepare messages for Anthropic
        history = []
        for m in (conv.messages or []):
            history.append({"role": m["role"], "content": m["content"]})
        history.append({"role": "user", "content": req.message})

        # 6. Stream response from Claude — with a tool-use loop so the founder can
        # manage their Desk conversationally ("remind me to…", "have the media buyer…").
        # Task tools are deterministic and low-risk (reversible, no spend), so they run
        # without an approval gate; money-moving writes still go through write_exec.
        full_response = ""
        try:
            for _turn in range(5):  # guard against a runaway tool loop
                async with anthropic.messages.stream(
                    model=model,
                    max_tokens=4096,
                    system=system_blocks,
                    messages=history,
                    tools=TASK_TOOLS,
                ) as response_stream:
                    async for text in response_stream.text_stream:
                        full_response += text
                        yield f"data: {json.dumps({'type': 'text', 'content': text})}\n\n"
                    final = await response_stream.get_final_message()

                tool_uses = [b for b in final.content if b.type == "tool_use"]
                if not tool_uses:
                    break

                # Record the assistant turn (incl. tool_use), then run each tool.
                history.append({"role": "assistant", "content": final.content})
                tool_results = []
                for tu in tool_uses:
                    result_text, action = await run_task_tool(db, brand_id, tu.name, tu.input)
                    tool_results.append(
                        {"type": "tool_result", "tool_use_id": tu.id, "content": result_text}
                    )
                    if action:
                        yield f"data: {json.dumps({'type': 'task_action', **action})}\n\n"
                history.append({"role": "user", "content": tool_results})
        except Exception as e:
            error_msg = f"AI response error: {str(e)}"
            yield f"data: {json.dumps({'type': 'error', 'content': error_msg})}\n\n"
            full_response = error_msg

        # 7. Save conversation to DB
        now = datetime.now(timezone.utc).isoformat()
        messages = list(conv.messages or [])
        messages.append({"role": "user", "content": req.message, "timestamp": now})
        messages.append({"role": "assistant", "content": full_response, "timestamp": now})
        await save_conversation_messages(db, str(conv.id), messages)

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


async def _get_snapshot_and_metrics(
    brand_id: str, days: int, db: AsyncSession
) -> tuple:
    """Try precomputed Redis cache first, fallback to live computation."""
    r = await get_redis()
    cached_raw = await r.get(f"precomputed:{brand_id}")

    if cached_raw:
        try:
            cached_data = json.loads(cached_raw)
            snapshot = UnifiedSnapshot(**cached_data["snapshot"])
            metrics = DerivedMetrics(**cached_data["metrics"])
            alerts = [Alert(**a) for a in cached_data["alerts"]]
            return snapshot, metrics, alerts
        except Exception:
            pass  # Fall through to live computation

    # Live computation — pass brand for category/tier-aware alert thresholds
    # and margin-aware contribution ROAS. Load ~7d-ago snapshot for fatigue WoW.
    brand = await get_brand_by_id(db, brand_id)
    snapshot = await fetch_unified_snapshot(brand_id, days, db)
    prev_snapshot = await load_prev_unified_snapshot(brand_id, db, days_ago=7)
    metrics = compute_derived_metrics(snapshot, brand=brand)
    alerts = generate_alerts(snapshot, metrics, brand=brand, prev_snapshot=prev_snapshot)
    return snapshot, metrics, alerts


# ─── Snapshot Endpoint ───────────────────────────────────────────────────────


@router.get("/snapshot", response_model=BrandSnapshot)
async def get_brand_snapshot(
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
    days: int = Query(30, ge=7, le=90),
):
    """
    Get the full computed snapshot: raw platform data + derived metrics + alerts.
    Useful for debugging the prompt or building frontend dashboards.
    """
    brand = await get_brand_by_id(db, brand_id)
    snapshot = await fetch_unified_snapshot(brand_id, days, db)
    prev_snapshot = await load_prev_unified_snapshot(brand_id, db, days_ago=7)
    metrics = compute_derived_metrics(snapshot, brand=brand)
    alerts = generate_alerts(snapshot, metrics, brand=brand, prev_snapshot=prev_snapshot)
    return BrandSnapshot(snapshot=snapshot, metrics=metrics, alerts=alerts)


# ─── Conversation CRUD ───────────────────────────────────────────────────────


@router.get("/conversations")
async def list_brand_conversations(
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """List all conversations for the current brand."""
    convos = await list_conversations(db, brand_id)
    return [
        {
            "id": str(conv.id),
            "message_count": len(conv.messages or []),
            "updated_at": conv.updated_at.isoformat() if conv.updated_at else None,
            "last_message": (conv.messages or [])[-1]["content"][:100]
            if conv.messages
            else None,
        }
        for conv in convos
    ]


@router.delete("/conversations/{conversation_id}")
async def delete_brand_conversation(
    conversation_id: str,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Delete a conversation."""
    deleted = await delete_conversation(db, conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"status": "ok", "deleted": conversation_id}
