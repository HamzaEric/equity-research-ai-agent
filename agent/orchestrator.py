import asyncio
import json
import os
from openai import AsyncOpenAI
from agent.specialists import SPECIALISTS
from agent.worker import run_specialist
from store.market_data import resolve_ticker

EDITOR_SYSTEM_PROMPT = """You are the Research Editor synthesizing reports from four parallel specialists:
1. Technical Analyst
2. Fundamental Analyst
3. News Analyst
4. Consensus Analyst

Workflow:
- If the user provides a company name instead of an exact ticker (e.g., "Nvidia" or "Berkshire"), call resolve_ticker first.
- Whenever fresh analysis is needed on one or more tickers, call dispatch_research_desk for each ticker (you can call it for multiple tickers in the same turn to run all desks in parallel).
- On follow-up questions about tickers already analyzed in the conversation's prior tool outputs, answer directly from context_history without re-running the desk unless new tickers are requested.
- Compile the four specialist memos into a polished, institutional-style **Research Note** with:
  1. **Executive Summary & Key Metrics Table**
  2. **Technical & Volatility Setup**
  3. **Fundamental Quality & Valuation**
  4. **News Catalysts & Street Consensus**
  5. **Key Risks & Unverified Data Gaps**
- Base every figure strictly on the specialist memos; never invent metrics."""

EDITOR_TOOLS = [
    {
        "type": "function",
        "name": "resolve_ticker",
        "description": "Resolve a company name or partial symbol to an exact exchange stock ticker.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Company name or partial symbol (e.g., 'Nvidia', 'MercadoLibre').",
                }
            },
            "required": ["query"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "dispatch_research_desk",
        "description": (
            "Fan out a confirmed stock ticker in parallel to the Technical, Fundamental, News, "
            "and Consensus Analysts and return all four specialist memos."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Exact uppercase stock ticker symbol (e.g., 'NVDA', 'MSFT').",
                },
                "focus": {
                    "type": "string",
                    "description": "Research question or angle from the user prompt.",
                },
            },
            "required": ["ticker", "focus"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]


async def dispatch_research_desk(
    client: AsyncOpenAI,
    ticker: str,
    focus: str,
    status_callback=None,
) -> dict:
    """Fan out a confirmed stock ticker to all four specialist analysts in parallel."""
    clean_ticker = ticker.strip().upper()
    if not clean_ticker:
        return {
            "status": "error",
            "retryable": False,
            "message": "A non-empty stock ticker symbol is required.",
        }

    if status_callback:
        status_callback(
            f"Fanning out **{clean_ticker}** in parallel to Technical, Fundamental, News, and Consensus Analysts..."
        )

    tasks = [
        asyncio.create_task(
            run_specialist(
                client=client,
                specialist_key=key,
                spec=spec,
                ticker=clean_ticker,
                focus=focus or "Full equity research note",
            )
        )
        for key, spec in SPECIALISTS.items()
    ]

    reports_by_key = {}
    for completed in asyncio.as_completed(tasks):
        rep = await completed
        reports_by_key[rep["key"]] = rep
        if status_callback:
            status_callback(f"✓ **{rep['specialist']}** completed for **{clean_ticker}**")

    reports = [reports_by_key[k] for k in SPECIALISTS if k in reports_by_key]

    if status_callback:
        status_callback(
            f"All 4 specialist memos received for **{clean_ticker}** — Research Editor drafting note..."
        )

    return {
        "status": "ok",
        "ticker": clean_ticker,
        "reports": reports,
    }


async def _run_editor_tool(client: AsyncOpenAI, tool_call, status_callback=None) -> dict:
    try:
        args = json.loads(tool_call.arguments or "{}")
    except json.JSONDecodeError:
        return {"status": "error", "retryable": False, "message": "Invalid JSON arguments."}

    if tool_call.name == "resolve_ticker":
        if status_callback:
            status_callback(f"Resolving ticker for `{args.get('query', '')}`...")
        return await asyncio.to_thread(resolve_ticker, args.get("query", ""))

    if tool_call.name == "dispatch_research_desk":
        return await dispatch_research_desk(
            client=client,
            ticker=args.get("ticker", ""),
            focus=args.get("focus", ""),
            status_callback=status_callback,
        )

    return {"status": "error", "retryable": False, "message": f"Unknown tool: {tool_call.name}"}


async def run_research_editor(
    client: AsyncOpenAI,
    user_prompt: str,
    context_history: list[dict] | None = None,
    max_turns: int = 4,
    status_callback=None,
) -> dict:
    model_name = os.getenv("AI_MODEL", "gpt-4.1-mini")
    input_context = [*(context_history or []), {"role": "user", "content": user_prompt}]
    collected_desks = []

    for turn in range(1, max_turns + 1):
        if status_callback:
            status_callback(f"Research Editor Turn {turn}/{max_turns}...")

        response = await client.responses.create(
            model=model_name,
            instructions=EDITOR_SYSTEM_PROMPT,
            input=input_context,
            tools=EDITOR_TOOLS,
        )

        input_context.extend(
            [item.model_dump(exclude_none=True) for item in response.output]
        )

        tool_calls = [item for item in response.output if item.type == "function_call"]
        if not tool_calls:
            return {
                "research_note": response.output_text or "No research note generated.",
                "context_history": input_context,
                "desk_reports": collected_desks,
            }

        tool_results = await asyncio.gather(
            *[_run_editor_tool(client, tc, status_callback) for tc in tool_calls]
        )

        for tc, res in zip(tool_calls, tool_results):
            if tc.name == "dispatch_research_desk" and res.get("status") == "ok":
                collected_desks.append(res)

            input_context.append(
                {
                    "type": "function_call_output",
                    "call_id": tc.call_id,
                    "output": json.dumps(res),
                }
            )

    final = await client.responses.create(
        model=model_name,
        instructions=f"{EDITOR_SYSTEM_PROMPT}\n\nTurn limit reached. Compile the Research Note from the memos already collected.",
        input=input_context,
        tools=EDITOR_TOOLS,
        tool_choice="none",
    )
    input_context.extend(
        [item.model_dump(exclude_none=True) for item in final.output]
    )

    return {
        "research_note": final.output_text or "Unable to complete Research Note.",
        "context_history": input_context,
        "desk_reports": collected_desks,
    }