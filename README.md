# Equity Research Desk

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.42%2B-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![OpenAI API](https://img.shields.io/badge/OpenAI_API-Async-412991?style=flat-square&logo=openai&logoColor=white)](https://platform.openai.com/)
[![Plotly](https://img.shields.io/badge/Plotly-Interactive_Charts-3F4F75?style=flat-square&logo=plotly&logoColor=white)](https://plotly.com/)
[![yfinance](https://img.shields.io/badge/Market_Data-yfinance-05B169?style=flat-square)](https://github.com/ranaroussi/yfinance)
[![SQLite](https://img.shields.io/badge/Storage-SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://www.sqlite.org/)

A Coinbase-styled multi-agent equity research terminal built with Streamlit and `AsyncOpenAI`. Given any public ticker or multi-company comparison prompt, the Research Editor dispatches four specialist analyst pods in parallel and renders a split workspace that separates AI-synthesized commentary from deterministic `yfinance` market telemetry.

---

## Architecture

<p align="center">
  <img src="assets/multi-agent.jpg" alt="Parallel Multi-Agent Stock Analyst Workflow" width="100%">
</p>

1. **Orchestration (`agent/orchestrator.py`):** The Research Editor receives the user prompt and dispatches Technical, Fundamental, News, and Consensus analysts concurrently via `asyncio.gather()`[cite: 8].
2. **Deterministic Tool Execution:** Each specialist queries `yfinance` tools returning a strict 3-state envelope (`ok`, `no_results`, or `error`)[cite: 8].
3. **Synthesis & Persistence (`store/db.py`):** Specialist memos return to the Research Editor (`tool_choice="none"`) to compile the Final Research Note, saving both `chat_history` and `context_history` to SQLite[cite: 8].

---

## Key Features

- **4-Pod Parallel Execution:** Runs Technical & Volatility, Fundamentals & FCF, News & Catalysts, and Wall Street Consensus analysts concurrently via `asyncio` before merging findings into an institutional Research Note.
- **Clear Separation of AI vs. Market Data:**
  - **AI Research Synthesis (Left Pane):** Pill-based navigation (`Executive Brief`, `Technical`, `Fundamental`, `News`, `Consensus`, `Full Note`) for reading synthesized commentary without long vertical scrolling.
  - **Deterministic `yfinance` Snapshot (Right Side Tabs):** Dedicated tabs (`Snapshot`, `90D Chart`, `Valuation & Ratios`) displaying verified market cap, forward/trailing P/E, margins, free cash flow, analyst price-target dispersion, RSI-14 & EWMA conditional volatility gauges, Wall Street rating distributions, and interactive 90-day Plotly price/volatility charts.
- **Multi-Ticker Comparison Mode:** Prompts comparing multiple equities (e.g., `Compare AAPL and MSFT`) render a top ticker pill switcher to toggle seamlessly between company workspaces.
- **Persistent Watchlist & Notes:** Stores research threads and conversation context locally in SQLite (`store/db.py`) with sidebar navigation.

---

## Project Structure

```text
equity-research-ai-agent/
├── .streamlit/
│   └── config.toml          # Coinbase dark theme (#0A0B0D canvas, #0052FF primary)
├── agent/
│   └── orchestrator.py      # Async Research Editor & 4 parallel analyst pods
├── store/
│   └── db.py                # SQLite conversation and context persistence
├── ui/
│   └── visuals.py           # Split Coinbase workspace, SVG gauges, Plotly charts
├── app.py                   # Streamlit entrypoint, custom CSS, sidebar watchlist
├── requirements.txt         # Cross-platform Python dependencies
├── .gitignore               # Excludes .env, .venv, SQLite .db files, and IDE metadata
└── README.md
```

---

## Local Setup

1. **Clone the repository**
   ```bash
   git clone [https://github.com/HamzaEric/equity-research-ai-agent.git](https://github.com/HamzaEric/equity-research-ai-agent.git)
   cd equity-research-ai-agent
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   Create a `.env` file in the project root:
   ```env
   AI_KEY=your_openai_compatible_api_key
   AI_URL=[https://api.openai.com/v1](https://api.openai.com/v1)
   AI_MODEL=gpt-4.1-mini
   ```

5. **Run the application**
   ```bash
   streamlit run app.py
   ```

---

## Deployment

### Streamlit Community Cloud
1. Connect **`HamzaEric/equity-research-ai-agent`** (`main` branch, main file `app.py`) on [share.streamlit.io](https://share.streamlit.io).
2. Add your credentials under **App Settings → Secrets**:
   ```toml
   AI_KEY = "your_openai_compatible_api_key"
   AI_URL = "[https://api.openai.com/v1](https://api.openai.com/v1)"
   AI_MODEL = "gpt-4.1-mini"
   ```

### Render
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`
- **Environment Variables:** `AI_KEY`, `AI_URL`, `AI_MODEL`
