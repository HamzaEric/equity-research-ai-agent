import numpy as np
import yfinance as yf


def resolve_ticker(query: str) -> dict:
    """Resolve a company name or partial symbol to an exact exchange ticker."""
    clean = query.strip()
    if not clean:
        return {
            "status": "error",
            "retryable": False,
            "message": "A non-empty company name or ticker symbol is required.",
        }

    try:
        search = yf.Search(clean, max_results=5)
        quotes = [
            {
                "symbol": q.get("symbol"),
                "name": q.get("shortname") or q.get("longname"),
                "exchange": q.get("exchDisp"),
                "type": q.get("quoteType"),
            }
            for q in (search.quotes or [])
            if q.get("quoteType") in {"EQUITY", "ETF"}
        ]
    except Exception as exc:
        return {"status": "error", "retryable": True, "message": f"Ticker search failed: {exc}"}

    if not quotes:
        return {
            "status": "no_results",
            "query": query,
            "message": f"No equity ticker matched '{query}'. Ask the user to confirm the ticker.",
        }

    return {"status": "ok", "matches": quotes[:4]}


def get_technical_data(ticker: str) -> dict:
    """Compute price trend, SMA-20/50, RSI-14, realized/EWMA volatility, drawdown, and 90D chart series."""
    symbol = ticker.strip().upper()
    if not symbol:
        return {"status": "error", "retryable": False, "message": "Ticker is required."}

    try:
        hist = yf.Ticker(symbol).history(period="1y", auto_adjust=True)
    except Exception as exc:
        return {"status": "error", "retryable": True, "message": f"Price history failed: {exc}"}

    if hist is None or hist.empty or len(hist) < 50:
        return {
            "status": "no_results",
            "ticker": symbol,
            "message": f"Insufficient price history for '{symbol}'. Verify ticker symbol.",
        }

    closes = hist["Close"].dropna()
    latest_close = float(closes.iloc[-1])
    sma_20 = float(closes.tail(20).mean())
    sma_50 = float(closes.tail(50).mean())

    # RSI-14 (Wilder smoothing)
    delta = closes.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi_14 = float((100 - (100 / (1 + rs))).iloc[-1])

    # 90-day returns, realized volatility, EWMA volatility, and max drawdown
    window_closes = closes.tail(90)
    log_rets = np.log(window_closes / window_closes.shift(1)).dropna()
    realized_vol_pct = float(log_rets.std() * np.sqrt(252) * 100)
    ewma_var = float(log_rets.ewm(alpha=0.06, adjust=False).var().iloc[-1])
    ewma_vol_pct = float(np.sqrt(ewma_var * 252) * 100)

    ret_1m_pct = ((latest_close - float(closes.iloc[-22])) / float(closes.iloc[-22])) * 100
    ret_3m_pct = ((latest_close - float(window_closes.iloc[0])) / float(window_closes.iloc[0])) * 100
    peak = window_closes.cummax()
    max_drawdown_pct = float(((window_closes - peak) / peak).min() * 100)

    # Rolling series for interactive Plotly rendering (stripped before sending to LLM)
    rolling_sma20 = closes.rolling(20).mean().reindex(window_closes.index)
    rolling_sma50 = closes.rolling(50).mean().reindex(window_closes.index)
    rolling_ewma_vol = (
        np.sqrt(log_rets.ewm(alpha=0.06, adjust=False).var() * 252) * 100
    ).reindex(window_closes.index)

    return {
        "status": "ok",
        "ticker": symbol,
        "latest_close_usd": round(latest_close, 2),
        "sma_20_usd": round(sma_20, 2),
        "sma_50_usd": round(sma_50, 2),
        "price_vs_sma50_pct": round(((latest_close - sma_50) / sma_50) * 100, 2),
        "rsi_14": round(rsi_14, 2),
        "return_1m_pct": round(ret_1m_pct, 2),
        "return_3m_pct": round(ret_3m_pct, 2),
        "annualized_realized_vol_pct": round(realized_vol_pct, 2),
        "ewma_conditional_vol_pct": round(ewma_vol_pct, 2),
        "max_drawdown_90d_pct": round(max_drawdown_pct, 2),
        "chart_series": {
            "dates": [d.strftime("%Y-%m-%d") for d in window_closes.index],
            "closes": [round(float(v), 2) for v in window_closes.values],
            "sma_20": [round(float(v), 2) if not np.isnan(v) else None for v in rolling_sma20.values],
            "sma_50": [round(float(v), 2) if not np.isnan(v) else None for v in rolling_sma50.values],
            "ewma_vol": [round(float(v), 2) if not np.isnan(v) else None for v in rolling_ewma_vol.values],
        },
    }


def get_fundamental_data(ticker: str) -> dict:
    """Fetch valuation multiples, margins, growth, free cash flow, and leverage."""
    symbol = ticker.strip().upper()
    if not symbol:
        return {"status": "error", "retryable": False, "message": "Ticker is required."}

    try:
        info = yf.Ticker(symbol).info or {}
    except Exception as exc:
        return {"status": "error", "retryable": True, "message": f"Fundamentals fetch failed: {exc}"}

    if not info.get("shortName") and not info.get("currentPrice") and not info.get("regularMarketPrice"):
        return {
            "status": "no_results",
            "ticker": symbol,
            "message": f"No fundamental profile found for '{symbol}'.",
        }

    return {
        "status": "ok",
        "ticker": symbol,
        "company_name": info.get("shortName") or info.get("longName"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "market_cap_usd": info.get("marketCap"),
        "trailing_pe": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "peg_ratio": info.get("pegRatio"),
        "enterprise_to_ebitda": info.get("enterpriseToEbitda"),
        "revenue_growth_yoy": info.get("revenueGrowth"),
        "earnings_growth_yoy": info.get("earningsGrowth"),
        "gross_margins": info.get("grossMargins"),
        "operating_margins": info.get("operatingMargins"),
        "profit_margins": info.get("profitMargins"),
        "free_cash_flow_usd": info.get("freeCashflow"),
        "debt_to_equity": info.get("debtToEquity"),
    }


def get_news_data(ticker: str) -> dict:
    """Fetch recent news headlines and publishers for catalyst analysis."""
    symbol = ticker.strip().upper()
    if not symbol:
        return {"status": "error", "retryable": False, "message": "Ticker is required."}

    try:
        raw_news = yf.Ticker(symbol).news or []
    except Exception as exc:
        return {"status": "error", "retryable": True, "message": f"News fetch failed: {exc}"}

    headlines = []
    for item in raw_news[:6]:
        content = item.get("content") if isinstance(item.get("content"), dict) else item
        title = content.get("title")
        if not title:
            continue
        provider = content.get("provider", {})
        publisher = provider.get("displayName") if isinstance(provider, dict) else content.get("publisher")
        headlines.append(
            {
                "title": title,
                "publisher": publisher or "Unknown",
                "published_at": content.get("pubDate") or content.get("providerPublishTime"),
            }
        )

    if not headlines:
        return {
            "status": "no_results",
            "ticker": symbol,
            "message": f"No recent news headlines found for '{symbol}'.",
        }

    return {
        "status": "ok",
        "ticker": symbol,
        "headline_count": len(headlines),
        "headlines": headlines,
    }


def get_consensus_data(ticker: str) -> dict:
    """Fetch Wall Street analyst consensus ratings, recommendation breakdown, and price targets."""
    symbol = ticker.strip().upper()
    if not symbol:
        return {"status": "error", "retryable": False, "message": "Ticker is required."}

    try:
        t = yf.Ticker(symbol)
        info = t.info or {}
        rec_summary = None
        try:
            df = t.recommendations_summary
            if df is not None and not df.empty:
                rec_summary = df.iloc[0].to_dict()
        except Exception:
            rec_summary = None
    except Exception as exc:
        return {"status": "error", "retryable": True, "message": f"Consensus fetch failed: {exc}"}

    current_price = info.get("currentPrice") or info.get("regularMarketPrice")
    target_mean = info.get("targetMeanPrice")
    implied_upside_pct = (
        round(((target_mean - current_price) / current_price) * 100, 2)
        if current_price and target_mean
        else None
    )

    if not target_mean and not info.get("recommendationKey") and not rec_summary:
        return {
            "status": "no_results",
            "ticker": symbol,
            "message": f"No Wall Street analyst consensus coverage found for '{symbol}'.",
        }

    return {
        "status": "ok",
        "ticker": symbol,
        "current_price_usd": current_price,
        "target_low_usd": info.get("targetLowPrice"),
        "target_mean_usd": target_mean,
        "target_median_usd": info.get("targetMedianPrice"),
        "target_high_usd": info.get("targetHighPrice"),
        "implied_upside_to_mean_pct": implied_upside_pct,
        "analyst_count": info.get("numberOfAnalystOpinions"),
        "recommendation_key": info.get("recommendationKey"),
        "recommendation_mean_score": info.get("recommendationMean"),
        "rating_distribution_current_month": rec_summary,
    }