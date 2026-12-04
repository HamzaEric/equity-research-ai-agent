import html
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st


def _render_html(raw: str) -> None:
    """Collapse HTML to a single line so Streamlit never parses it as a Markdown code block."""
    st.markdown(" ".join(raw.split()), unsafe_allow_html=True)


def _extract_raw(reports: list[dict], key: str) -> dict:
    for rep in reports:
        if rep.get("key") == key:
            for item in rep.get("raw_data") or []:
                if item.get("status") == "ok":
                    return item
    return {}


def _extract_memo(reports: list[dict], key: str) -> str:
    for rep in reports:
        if rep.get("key") == key:
            return rep.get("memo") or "No memo available."
    return "No memo available."


def _fmt_compact_usd(val) -> str:
    if val is None:
        return "N/A"
    try:
        num = float(val)
    except (TypeError, ValueError):
        return "N/A"
    abs_num = abs(num)
    sign = "-" if num < 0 else ""
    if abs_num >= 1e12:
        return f"{sign}${abs_num / 1e12:.2f}T"
    if abs_num >= 1e9:
        return f"{sign}${abs_num / 1e9:.2f}B"
    if abs_num >= 1e6:
        return f"{sign}${abs_num / 1e6:.2f}M"
    return f"{sign}${abs_num:,.2f}"


def _fmt_pct_ratio(val) -> str:
    if val is None:
        return "N/A"
    try:
        num = float(val)
    except (TypeError, ValueError):
        return "N/A"
    if abs(num) <= 2.5:
        num *= 100.0
    return f"{num:.1f}%"


def _fmt_mult(val) -> str:
    if val is None:
        return "N/A"
    try:
        return f"{float(val):.1f}x"
    except (TypeError, ValueError):
        return "N/A"


def _render_kpi_row(items: list[tuple[str, str, str | None]]) -> None:
    cards = []
    for label, value, sub in items:
        sub_html = (
            f'<div style="font-size:11px; color:#8A919E; margin-top:3px;">{html.escape(sub)}</div>'
            if sub
            else ""
        )
        cards.append(
            f'<div style="background:#0A0B0D; border:1px solid #262930; border-radius:12px; padding:12px 14px;">'
            f'<div style="font-size:11px; font-weight:600; color:#8A919E; text-transform:uppercase; letter-spacing:0.04em;">{html.escape(label)}</div>'
            f'<div style="font-family:\'JetBrains Mono\',monospace; font-size:18px; font-weight:700; color:#FFFFFF; margin-top:4px;">{html.escape(value)}</div>'
            f"{sub_html}</div>"
        )
    _render_html(
        f'<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(165px, 1fr)); gap:10px; margin:8px 0 14px 0; width:100%;">{"".join(cards)}</div>'
    )


def _render_overview_visuals(
    ticker: str,
    tech: dict,
    cons: dict,
    key_prefix: str,
) -> None:
    price = float(tech.get("latest_close_usd") or cons.get("current_price_usd") or 0.0)
    rsi = float(tech.get("rsi_14") or 50.0)
    realized_vol = float(tech.get("annualized_realized_vol_pct") or 0.0)
    ewma_vol = float(tech.get("ewma_conditional_vol_pct") or 0.0)
    max_vol = max(realized_vol, ewma_vol, 1.0)

    pt_low = float(cons.get("target_low_usd") or price * 0.85)
    pt_mean = float(cons.get("target_mean_usd") or price)
    pt_high = float(cons.get("target_high_usd") or price * 1.25)
    upside = cons.get("implied_upside_to_mean_pct")

    span = max(pt_high - pt_low, 1.0)
    spot_pct = min(max((price - pt_low) / span, 0.0), 1.0)
    mean_pct = min(max((pt_mean - pt_low) / span, 0.0), 1.0)
    spot_x = round(16 + 348 * spot_pct, 1)
    mean_x = round(16 + 348 * mean_pct, 1)

    rsi_clamped = min(max(rsi, 0.0), 100.0)
    rsi_dash = round(220 * (rsi_clamped / 100.0), 1)
    rsi_color = "#DF5F67" if rsi < 35 else ("#05B169" if rsi > 65 else "#0052FF")

    dist = cons.get("rating_distribution_current_month") or {}
    rating_total = sum(
        int(dist.get(k, 0))
        for k in ("strongBuy", "buy", "hold", "sell", "strongSell")
    )
    pt_count = cons.get("analyst_count") or 0
    audit_badge = (
        f"Panel Mismatch: {pt_count} PT vs {rating_total} Ratings"
        if rating_total and pt_count and rating_total != pt_count
        else "4 Parallel Pods Verified"
    )
    badge_style = (
        "background:rgba(245,158,11,0.15); color:#F59E0B;"
        if "Mismatch" in audit_badge
        else "background:rgba(5,177,105,0.15); color:#05B169;"
    )
    upside_label = f"{upside:+.1f}% Upside" if upside is not None else "Price Range"

    col_dag, col_targets = st.columns([1.15, 1.0])

    with col_dag:
        _render_html(
            f"""
            <div style="background:#0A0B0D; border:1px solid #262930; border-radius:14px; padding:16px; height:232px; display:flex; flex-direction:column; justify-content:space-between;">
                <div style="display:flex; justify-content:space-between; align-items:center; font-size:12px; font-weight:600; color:#8A919E; margin-bottom:6px;">
                    <span>Parallel Analyst Pipeline</span>
                    <span style="padding:4px 10px; border-radius:999px; font-size:11px; font-weight:600; {badge_style}">{html.escape(audit_badge)}</span>
                </div>
                <svg viewBox="0 0 480 164" style="width:100%; height:164px; display:block;">
                    <path d="M 142 22 C 205 22, 222 82, 292 82" stroke="#0052FF" stroke-width="2" stroke-dasharray="5 5" fill="none" />
                    <path d="M 142 62 C 205 62, 222 82, 292 82" stroke="#0052FF" stroke-width="2" stroke-dasharray="5 5" fill="none" />
                    <path d="M 142 102 C 205 102, 222 82, 292 82" stroke="#0052FF" stroke-width="2" stroke-dasharray="5 5" fill="none" />
                    <path d="M 142 142 C 205 142, 222 82, 292 82" stroke="#0052FF" stroke-width="2" stroke-dasharray="5 5" fill="none" />
                    <rect x="4" y="8" width="138" height="28" rx="14" fill="#1E2026" stroke="#2E323B" />
                    <circle cx="19" cy="22" r="4" fill="#DF5F67" />
                    <text x="30" y="26" fill="#FFFFFF" font-size="11" font-weight="600" font-family="Inter, sans-serif">Technical</text>
                    <rect x="4" y="48" width="138" height="28" rx="14" fill="#1E2026" stroke="#2E323B" />
                    <circle cx="19" cy="62" r="4" fill="#05B169" />
                    <text x="30" y="66" fill="#FFFFFF" font-size="11" font-weight="600" font-family="Inter, sans-serif">Fundamental</text>
                    <rect x="4" y="88" width="138" height="28" rx="14" fill="#1E2026" stroke="#2E323B" />
                    <circle cx="19" cy="102" r="4" fill="#F59E0B" />
                    <text x="30" y="106" fill="#FFFFFF" font-size="11" font-weight="600" font-family="Inter, sans-serif">News &amp; Events</text>
                    <rect x="4" y="128" width="138" height="28" rx="14" fill="#1E2026" stroke="#2E323B" />
                    <circle cx="19" cy="142" r="4" fill="#0052FF" />
                    <text x="30" y="146" fill="#FFFFFF" font-size="11" font-weight="600" font-family="Inter, sans-serif">Consensus</text>
                    <rect x="292" y="44" width="182" height="76" rx="14" fill="#141519" stroke="#0052FF" stroke-width="1.8" />
                    <text x="308" y="68" fill="#578BFA" font-size="10" font-weight="700" font-family="Inter, sans-serif">RESEARCH EDITOR</text>
                    <text x="308" y="88" fill="#FFFFFF" font-size="13" font-weight="700" font-family="Inter, sans-serif">{html.escape(ticker)} Brief Ready</text>
                    <text x="308" y="106" fill="#8A919E" font-size="11" font-family="Inter, sans-serif">4 Parallel Feeds Merged</text>
                </svg>
            </div>
            """
        )

    with col_targets:
        realized_w = min(realized_vol / max_vol * 100, 100)
        ewma_w = min(ewma_vol / max_vol * 100, 100)
        _render_html(
            f"""
            <div style="background:#0A0B0D; border:1px solid #262930; border-radius:14px; padding:16px; height:232px; display:flex; flex-direction:column; justify-content:space-between;">
                <div style="display:flex; justify-content:space-between; align-items:center; font-size:12px; font-weight:600; color:#8A919E; margin-bottom:6px;">
                    <span>Analyst Price Targets</span>
                    <span style="padding:4px 10px; border-radius:999px; font-size:11px; font-weight:600; background:rgba(5,177,105,0.15); color:#05B169;">{html.escape(upside_label)}</span>
                </div>
                <svg viewBox="0 0 380 82" style="width:100%; height:82px; display:block;">
                    <defs>
                        <linearGradient id="cbGrad_{html.escape(key_prefix)}" x1="0%" y1="0%" x2="100%" y2="0%">
                            <stop offset="0%" stop-color="#DF5F67" />
                            <stop offset="45%" stop-color="#0052FF" />
                            <stop offset="100%" stop-color="#05B169" />
                        </linearGradient>
                    </defs>
                    <rect x="16" y="36" width="348" height="8" rx="4" fill="url(#cbGrad_{html.escape(key_prefix)})" />
                    <text x="16" y="64" fill="#8A919E" font-size="10" font-family="JetBrains Mono, monospace">${pt_low:,.0f} Low</text>
                    <line x1="{spot_x}" y1="20" x2="{spot_x}" y2="52" stroke="#FFFFFF" stroke-width="2.5" />
                    <circle cx="{spot_x}" cy="18" r="4" fill="#FFFFFF" />
                    <text x="{max(spot_x - 22, 10)}" y="11" fill="#FFFFFF" font-size="10" font-weight="700" font-family="JetBrains Mono, monospace">${price:,.2f}</text>
                    <line x1="{mean_x}" y1="26" x2="{mean_x}" y2="54" stroke="#578BFA" stroke-width="2" stroke-dasharray="3 2" />
                    <text x="{min(max(mean_x - 32, 70), 265)}" y="68" fill="#578BFA" font-size="10" font-weight="700" font-family="JetBrains Mono, monospace">Mean ${pt_mean:,.2f}</text>
                    <text x="310" y="64" fill="#05B169" font-size="10" font-family="JetBrains Mono, monospace">${pt_high:,.0f} High</text>
                </svg>
                <div style="display:flex; align-items:center; gap:14px; margin-top:4px;">
                    <svg viewBox="0 0 180 95" style="width:138px; height:76px; flex-shrink:0;">
                        <path d="M 20 80 A 70 70 0 0 1 160 80" fill="none" stroke="#1E2026" stroke-width="12" stroke-linecap="round" />
                        <path d="M 20 80 A 70 70 0 0 1 160 80" fill="none" stroke="{rsi_color}" stroke-width="12" stroke-linecap="round" stroke-dasharray="{rsi_dash} 220" />
                        <text x="90" y="68" text-anchor="middle" fill="#FFFFFF" font-size="17" font-weight="700" font-family="JetBrains Mono, monospace">{rsi:.1f}</text>
                        <text x="90" y="84" text-anchor="middle" fill="#8A919E" font-size="10" font-family="Inter, sans-serif">RSI-14</text>
                    </svg>
                    <div style="flex:1; font-size:11px;">
                        <div style="margin-bottom:10px;">
                            <div style="display:flex; justify-content:space-between; color:#8A919E; margin-bottom:4px;">
                                <span>Realized Vol</span>
                                <span style="font-family:'JetBrains Mono',monospace; color:#FFFFFF;">{realized_vol:.1f}%</span>
                            </div>
                            <div style="height:6px; background:#1E2026; border-radius:999px;">
                                <div style="width:{realized_w:.1f}%; height:100%; background:#0052FF; border-radius:999px;"></div>
                            </div>
                        </div>
                        <div>
                            <div style="display:flex; justify-content:space-between; color:#8A919E; margin-bottom:4px;">
                                <span>EWMA Cond. Vol</span>
                                <span style="font-family:'JetBrains Mono',monospace; color:#DF5F67;">{ewma_vol:.1f}%</span>
                            </div>
                            <div style="height:6px; background:#1E2026; border-radius:999px;">
                                <div style="width:{ewma_w:.1f}%; height:100%; background:#DF5F67; border-radius:999px;"></div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            """
        )


def _render_price_chart(ticker: str, tech: dict, ret_is_pos: bool, chart_key: str) -> None:
    series = tech.get("chart_series")
    if not series or not series.get("dates"):
        st.info("No historical price series returned for this ticker.")
        return

    line_color = "#05B169" if ret_is_pos else "#DF5F67"
    fill_rgba = "rgba(5, 177, 105, 0.14)" if ret_is_pos else "rgba(223, 95, 103, 0.14)"

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.06,
        row_heights=[0.70, 0.30],
    )
    fig.add_trace(
        go.Scatter(
            x=series["dates"],
            y=series["closes"],
            name="Price",
            fill="tozeroy",
            fillcolor=fill_rgba,
            line=dict(color=line_color, width=2.4),
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=series["dates"],
            y=series["sma_20"],
            name="20D SMA",
            line=dict(color="#0052FF", width=1.4, dash="dot"),
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=series["dates"],
            y=series["sma_50"],
            name="50D SMA",
            line=dict(color="#8A919E", width=1.4, dash="dash"),
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=series["dates"],
            y=series["ewma_vol"],
            name="EWMA Vol %",
            fill="tozeroy",
            fillcolor="rgba(0, 82, 255, 0.14)",
            line=dict(color="#0052FF", width=1.8),
        ),
        row=2,
        col=1,
    )
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0A0B0D",
        plot_bgcolor="#0A0B0D",
        height=350,
        margin=dict(l=14, r=14, t=34, b=14),
        font=dict(family="Inter, sans-serif", size=11, color="#8A919E"),
        title=dict(
            text=f"{ticker} • 90-Day Price Action & EWMA Volatility",
            font=dict(size=13, color="#FFFFFF"),
        ),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False, linecolor="#262930")
    fig.update_yaxes(title_text="USD", row=1, col=1, gridcolor="#1E2026", zeroline=False)
    fig.update_yaxes(title_text="Vol %", row=2, col=1, gridcolor="#1E2026", zeroline=False)
    st.plotly_chart(fig, width="stretch", key=chart_key)


def _render_consensus_bar(cons: dict) -> None:
    dist = cons.get("rating_distribution_current_month") or {}
    buckets = [
        ("Strong Buy", int(dist.get("strongBuy", 0)), "#05B169"),
        ("Buy", int(dist.get("buy", 0)), "#34D399"),
        ("Hold", int(dist.get("hold", 0)), "#8A919E"),
        ("Sell", int(dist.get("sell", 0)), "#F59E0B"),
        ("Strong Sell", int(dist.get("strongSell", 0)), "#DF5F67"),
    ]
    total = sum(b[1] for b in buckets)
    if total <= 0:
        return

    segments = []
    legends = []
    for label, count, color in buckets:
        if count > 0:
            pct = (count / total) * 100
            segments.append(
                f'<div style="width:{pct:.2f}%; background:{color}; height:100%;" title="{label}: {count}"></div>'
            )
        legends.append(
            f'<span style="display:inline-flex; align-items:center; gap:5px; font-size:12px; color:#D1D5DB;">'
            f'<span style="width:8px; height:8px; border-radius:50%; background:{color};"></span>'
            f"{label}: <strong>{count}</strong></span>"
        )

    _render_html(
        f"""
        <div style="background:#0A0B0D; border:1px solid #262930; border-radius:12px; padding:14px 16px; margin-bottom:14px; width:100%;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <span style="font-size:12px; font-weight:600; color:#8A919E; text-transform:uppercase; letter-spacing:0.04em;">
                    Wall Street Rating Distribution ({total} Ratings)
                </span>
                <span style="font-family:'JetBrains Mono',monospace; font-size:12px; color:#578BFA;">
                    Score: {cons.get("recommendation_mean_score") or "N/A"} / 5.0
                </span>
            </div>
            <div style="display:flex; height:10px; border-radius:999px; overflow:hidden; background:#1E2026; gap:2px; margin-bottom:10px;">
                {"".join(segments)}
            </div>
            <div style="display:flex; flex-wrap:wrap; gap:14px;">
                {"".join(legends)}
            </div>
        </div>
        """
    )


def render_research_card(
    research_note: str,
    desk_reports: list[dict] | None = None,
    key_prefix: str = "card",
) -> None:
    """Render a full-width, pill-tabbed Coinbase research workspace."""
    if not desk_reports:
        st.markdown(research_note)
        return

    active_desk = desk_reports[0]
    if len(desk_reports) > 1:
        ticker_options = [d.get("ticker", f"Asset {i+1}") for i, d in enumerate(desk_reports)]
        chosen_ticker = (
            st.pills(
                "Select Ticker",
                options=ticker_options,
                default=ticker_options[0],
                selection_mode="single",
                key=f"{key_prefix}_ticker_pills",
                label_visibility="collapsed",
            )
            or ticker_options[0]
        )
        active_desk = next(
            (d for d in desk_reports if d.get("ticker") == chosen_ticker),
            desk_reports[0],
        )

    ticker = active_desk.get("ticker", "TICKER")
    reports = active_desk.get("reports", [])
    tech = _extract_raw(reports, "technical")
    fund = _extract_raw(reports, "fundamental")
    cons = _extract_raw(reports, "consensus")

    company_name = fund.get("company_name") or ticker
    sector = fund.get("sector") or "Equities"
    price = float(tech.get("latest_close_usd") or cons.get("current_price_usd") or 0.0)
    ret_1m = tech.get("return_1m_pct")
    rec_key = (cons.get("recommendation_key") or "hold").replace("_", " ").upper()

    ret_is_pos = (ret_1m or 0) >= 0
    ret_color = "#05B169" if ret_is_pos else "#DF5F67"
    ret_arrow = "↗" if ret_is_pos else "↘"
    ret_str = f"{ret_arrow} {abs(ret_1m):.2f}% (1M)" if ret_1m is not None else "Live Snapshot"

    _render_html(
        f"""
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; background:#0A0B0D; border:1px solid #262930; border-radius:14px; padding:14px 18px; margin-bottom:12px; width:100%;">
            <div style="display:flex; align-items:center; gap:12px;">
                <div style="width:40px; height:40px; border-radius:50%; background:#0052FF; color:#FFFFFF; font-family:'JetBrains Mono',monospace; font-weight:700; font-size:13px; display:flex; align-items:center; justify-content:center;">
                    {html.escape(ticker[:4])}
                </div>
                <div>
                    <div style="font-size:16px; font-weight:700; color:#FFFFFF;">
                        {html.escape(company_name)} <span style="color:#8A919E; font-weight:500;">({html.escape(ticker)})</span>
                    </div>
                    <div style="font-size:12px; color:#8A919E; margin-top:2px;">
                        {html.escape(sector)} • Street Consensus: <span style="color:#FFFFFF; font-weight:600;">{html.escape(rec_key)}</span>
                    </div>
                </div>
            </div>
            <div style="text-align:right;">
                <div style="font-family:'JetBrains Mono',monospace; font-size:22px; font-weight:700; color:#FFFFFF; letter-spacing:-0.02em;">
                    ${price:,.2f}
                </div>
                <div style="font-family:'JetBrains Mono',monospace; font-size:12px; font-weight:600; margin-top:2px; color:{ret_color};">
                    {html.escape(ret_str)}
                </div>
            </div>
        </div>
        """
    )

    sections = [
        "Overview",
        "Chart & Technicals",
        "Fundamentals",
        "News & Consensus",
        "Full Research Note",
    ]
    active_view = (
        st.pills(
            "Section",
            options=sections,
            default="Overview",
            selection_mode="single",
            key=f"{key_prefix}_{ticker}_nav_pills",
            label_visibility="collapsed",
        )
        or "Overview"
    )

    if active_view == "Overview":
        # 1. Fundamentals & Valuation strip right at the top
        _render_kpi_row(
            [
                ("Market Cap", _fmt_compact_usd(fund.get("market_cap_usd")), fund.get("industry")),
                ("Forward P/E", _fmt_mult(fund.get("forward_pe")), f"Trailing: {_fmt_mult(fund.get('trailing_pe'))}"),
                ("Gross Margin", _fmt_pct_ratio(fund.get("gross_margins")), f"Operating: {_fmt_pct_ratio(fund.get('operating_margins'))}"),
                ("Free Cash Flow", _fmt_compact_usd(fund.get("free_cash_flow_usd")), f"Rev Growth: {_fmt_pct_ratio(fund.get('revenue_growth_yoy'))}"),
                (
                    "Mean Target",
                    f"${float(cons.get('target_mean_usd') or 0):,.2f}" if cons.get("target_mean_usd") else "N/A",
                    f"Upside: {cons.get('implied_upside_to_mean_pct'):+.1f}%" if cons.get("implied_upside_to_mean_pct") is not None else None,
                ),
            ]
        )

        # 2. Parallel Pipeline & Price Target Dispersion cards
        _render_overview_visuals(ticker, tech, cons, key_prefix=f"{key_prefix}_{ticker}")

        # 3. Full-width, full-height Pod / Summary Switcher (no tiny scroll window)
        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
        pod_options = ["Executive Brief", "Technical", "Fundamental", "News", "Consensus"]
        chosen_pod = (
            st.pills(
                "Inspect Memo",
                options=pod_options,
                default="Executive Brief",
                selection_mode="single",
                key=f"{key_prefix}_{ticker}_pod_pills",
                label_visibility="collapsed",
            )
            or "Executive Brief"
        )
        with st.container(border=True):
            if chosen_pod == "Executive Brief":
                exec_summary = research_note.split("\n## ")[0].split("\n2. ")[0].strip()
                st.markdown(exec_summary)
            else:
                st.markdown(_extract_memo(reports, chosen_pod.lower()))

    elif active_view == "Chart & Technicals":
        _render_kpi_row(
            [
                ("20-Day SMA", f"${tech.get('sma_20_usd', 0):,.2f}" if tech.get("sma_20_usd") else "N/A", None),
                (
                    "50-Day SMA",
                    f"${tech.get('sma_50_usd', 0):,.2f}" if tech.get("sma_50_usd") else "N/A",
                    f"Vs 50D: {tech.get('price_vs_sma50_pct'):+.1f}%" if tech.get("price_vs_sma50_pct") is not None else None,
                ),
                ("RSI-14", f"{tech.get('rsi_14', 0):.1f}" if tech.get("rsi_14") is not None else "N/A", "Momentum"),
                (
                    "90D Max Drawdown",
                    f"{tech.get('max_drawdown_90d_pct', 0):.1f}%" if tech.get("max_drawdown_90d_pct") is not None else "N/A",
                    f"EWMA Vol: {tech.get('ewma_conditional_vol_pct', 0):.1f}%",
                ),
            ]
        )
        _render_price_chart(
            ticker=ticker,
            tech=tech,
            ret_is_pos=ret_is_pos,
            chart_key=f"{key_prefix}_{ticker}_chart",
        )
        with st.container(border=True):
            st.markdown(_extract_memo(reports, "technical"))

    elif active_view == "Fundamentals":
        _render_kpi_row(
            [
                ("Revenue Growth", _fmt_pct_ratio(fund.get("revenue_growth_yoy")), f"Earnings: {_fmt_pct_ratio(fund.get('earnings_growth_yoy'))}"),
                ("Net Margin", _fmt_pct_ratio(fund.get("profit_margins")), f"Gross: {_fmt_pct_ratio(fund.get('gross_margins'))}"),
                ("Free Cash Flow", _fmt_compact_usd(fund.get("free_cash_flow_usd")), f"EV/EBITDA: {_fmt_mult(fund.get('enterprise_to_ebitda'))}"),
                (
                    "Debt / Equity",
                    f"{fund.get('debt_to_equity'):.1f}%" if fund.get("debt_to_equity") is not None else "N/A",
                    f"PEG: {_fmt_mult(fund.get('peg_ratio'))}",
                ),
            ]
        )
        with st.container(border=True):
            st.markdown(_extract_memo(reports, "fundamental"))

    elif active_view == "News & Consensus":
        _render_consensus_bar(cons)
        col_news, col_cons = st.columns(2)
        with col_news:
            with st.container(border=True):
                st.markdown("#### News & Catalysts")
                st.markdown(_extract_memo(reports, "news"))
        with col_cons:
            with st.container(border=True):
                st.markdown("#### Street Consensus")
                st.markdown(_extract_memo(reports, "consensus"))

    elif active_view == "Full Research Note":
        with st.container(border=True):
            st.markdown(research_note)


def render_desk_visuals(desk_reports: list[dict], key_prefix: str = "desk") -> None:
    """Backward-compatible wrapper."""
    render_research_card("", desk_reports=desk_reports, key_prefix=key_prefix)