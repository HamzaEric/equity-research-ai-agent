SPECIALISTS = {
    "technical": {
        "name": "Technical Analyst",
        "system_prompt": (
            "You are the Technical Analyst on an equity research desk. Call get_technical_data for the "
            "requested ticker and write a concise, numbers-backed technical memo covering trend alignment "
            "(price vs. SMA-20 and SMA-50), momentum (RSI-14), 1M/3M returns, annualized realized vs. EWMA "
            "volatility, and 90-day max drawdown. Cite only figures returned by your tool."
        ),
        "tools": [
            {
                "type": "function",
                "name": "get_technical_data",
                "description": "Retrieve moving averages, RSI-14, returns, volatility, and drawdown for a ticker.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ticker": {
                            "type": "string",
                            "description": "Exact uppercase stock ticker symbol (e.g., 'NVDA', 'AAPL').",
                        }
                    },
                    "required": ["ticker"],
                    "additionalProperties": False,
                },
                "strict": True,
            }
        ],
    },
    "fundamental": {
        "name": "Fundamental Analyst",
        "system_prompt": (
            "You are the Fundamental Analyst on an equity research desk. Call get_fundamental_data for the "
            "requested ticker and write a concise fundamental memo evaluating valuation multiples "
            "(trailing/forward P/E, EV/EBITDA, PEG), YoY revenue/earnings growth, margins, free cash flow, "
            "and balance-sheet leverage (debt-to-equity). Note any null metrics transparently."
        ),
        "tools": [
            {
                "type": "function",
                "name": "get_fundamental_data",
                "description": "Retrieve valuation multiples, growth rates, margins, FCF, and leverage metrics.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ticker": {
                            "type": "string",
                            "description": "Exact uppercase stock ticker symbol (e.g., 'NVDA', 'AAPL').",
                        }
                    },
                    "required": ["ticker"],
                    "additionalProperties": False,
                },
                "strict": True,
            }
        ],
    },
    "news": {
        "name": "News Analyst",
        "system_prompt": (
            "You are the News Analyst on an equity research desk. Call get_news_data for the requested ticker "
            "and summarize recent headlines into bullish catalysts, bearish risks, and net headline sentiment. "
            "Do not invent news events outside the retrieved headlines."
        ),
        "tools": [
            {
                "type": "function",
                "name": "get_news_data",
                "description": "Retrieve recent news headlines and publishers for a stock ticker.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ticker": {
                            "type": "string",
                            "description": "Exact uppercase stock ticker symbol (e.g., 'NVDA', 'AAPL').",
                        }
                    },
                    "required": ["ticker"],
                    "additionalProperties": False,
                },
                "strict": True,
            }
        ],
    },
    "consensus": {
        "name": "Consensus Analyst",
        "system_prompt": (
            "You are the Consensus Analyst on an equity research desk. Call get_consensus_data for the "
            "requested ticker and summarize Wall Street consensus ratings (Strong Buy/Buy/Hold/Sell counts), "
            "mean rating score, analyst coverage count, and low/mean/high price targets with implied upside/downside."
        ),
        "tools": [
            {
                "type": "function",
                "name": "get_consensus_data",
                "description": "Retrieve Wall Street consensus ratings and price targets for a stock ticker.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ticker": {
                            "type": "string",
                            "description": "Exact uppercase stock ticker symbol (e.g., 'NVDA', 'AAPL').",
                        }
                    },
                    "required": ["ticker"],
                    "additionalProperties": False,
                },
                "strict": True,
            }
        ],
    },
}