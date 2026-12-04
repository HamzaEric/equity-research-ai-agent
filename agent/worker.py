import asyncio
import json
import os
from openai import AsyncOpenAI
from store.market_data import (
    get_technical_data,
    get_fundamental_data,
    get_news_data,
    get_consensus_data,
)

TOOL_HANDLERS = {
    "get_technical_data": lambda args: get_technical_data(args.get("ticker", "")),
    "get_fundamental_data": lambda args: get_fundamental_data(args.get("ticker", "")),
    "get_news_data": lambda args: get_news_data(args.get("ticker", "")),
    "get_consensus_data": lambda args: get_consensus_data(args.get("ticker", "")),
}


async def _run_worker_tool(tool_call) -> dict:
    try:
        args = json.loads(tool_call.arguments or "{}")
    except json.JSONDecodeError:
        return {"status": "error", "retryable": False, "message": "Invalid JSON arguments."}

    handler = TOOL_HANDLERS.get(tool_call.name)
    if not handler:
        return {"status": "error", "retryable": False, "message": f"Unknown tool: {tool_call.name}"}

    try:
        return await asyncio.to_thread(handler, args)
    except Exception as exc:
        return {"status": "error", "retryable": False, "message": str(exc)}


async def run_specialist(
    client: AsyncOpenAI,
    specialist_key: str,
    spec: dict,
    ticker: str,
    focus: str,
    max_turns: int = 3,
) -> dict:
    model_name = os.getenv("AI_MODEL", "gpt-5.6-luna")
    input_context = [
        {
            "role": "user",
            "content": f"Prepare your specialist memo for ticker {ticker}. Research focus: {focus}",
        }
    ]
    raw_outputs = []

    for _turn in range(max_turns):
        response = await client.responses.create(
            model=model_name,
            instructions=spec["system_prompt"],
            input=input_context,
            tools=spec["tools"],
        )

        input_context.extend(
            [item.model_dump(exclude_none=True) for item in response.output]
        )

        tool_calls = [item for item in response.output if item.type == "function_call"]
        if not tool_calls:
            return {
                "specialist": spec["name"],
                "key": specialist_key,
                "ticker": ticker,
                "status": "ok",
                "memo": response.output_text or "No memo generated.",
                "raw_data": raw_outputs,
            }

        results = await asyncio.gather(*[_run_worker_tool(tc) for tc in tool_calls])
        for tc, res in zip(tool_calls, results):
            raw_outputs.append(res)
            # Keep raw chart arrays in raw_outputs for Streamlit while omitting them from LLM context
            llm_payload = {k: v for k, v in res.items() if k != "chart_series"}
            input_context.append(
                {
                    "type": "function_call_output",
                    "call_id": tc.call_id,
                    "output": json.dumps(llm_payload),
                }
            )

    final = await client.responses.create(
        model=model_name,
        instructions=f"{spec['system_prompt']}\n\nTurn limit reached. Summarize only the retrieved data.",
        input=input_context,
        tools=spec["tools"],
        tool_choice="none",
    )

    return {
        "specialist": spec["name"],
        "key": specialist_key,
        "ticker": ticker,
        "status": "partial",
        "memo": final.output_text or "Partial memo unavailable.",
        "raw_data": raw_outputs,
    }