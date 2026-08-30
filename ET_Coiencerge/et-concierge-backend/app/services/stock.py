import re
import urllib.request
import json

# Your Finnhub API key
FINNHUB_API_KEY = "d73s4h9r01qjjol4580gd73s4h9r01qjjol45810"

# Common stock ticker mappings
TICKER_MAP = {
    "reliance":   "RELIANCE.BSE",
    "tcs":        "TCS.BSE",
    "infosys":    "INFY",
    "hdfc":       "HDFCBANK.BSE",
    "icici":      "ICICIBANK.BSE",
    "wipro":      "WIPRO.BSE",
    "apple":      "AAPL",
    "google":     "GOOGL",
    "tesla":      "TSLA",
    "microsoft":  "MSFT",
    "amazon":     "AMZN",
    "nifty":      "^NSEI",
    "sensex":     "^BSESN",
}

def extract_ticker(message: str) -> str:
    message_lower = message.lower()
    for name, ticker in TICKER_MAP.items():
        if name in message_lower:
            return ticker
    # Check for direct ticker mention (e.g. "AAPL", "TCS")
    words = message.upper().split()
    for word in words:
        if len(word) >= 2 and len(word) <= 6 and word.isalpha():
            return word
    return None

def get_live_stock_price(ticker: str) -> dict:
    try:
        url = f"https://finnhub.io/api/v1/quote?symbol={ticker}&token={FINNHUB_API_KEY}"
        with urllib.request.urlopen(url, timeout=5) as response:
            data = json.loads(response.read())
            if data.get("c", 0) > 0:
                return {
                    "ticker":  ticker,
                    "price":   data["c"],
                    "change":  data["d"],
                    "pct":     data["dp"],
                    "high":    data["h"],
                    "low":     data["l"],
                    "open":    data["o"]
                }
    except Exception as e:
        print(f"Stock API error: {e}")
    return None

def get_live_stock_context(message: str) -> str:
    ticker = extract_ticker(message)
    if not ticker:
        return None

    data = get_live_stock_price(ticker)
    if not data:
        return None

    direction = "▲" if data["change"] >= 0 else "▼"
    context = f"""LIVE MARKET DATA:
Stock: {data['ticker']}
Current Price: ${data['price']:.2f}
Change: {direction} {data['change']:.2f} ({data['pct']:.2f}%)
Today's High: ${data['high']:.2f}
Today's Low: ${data['low']:.2f}
Open: ${data['open']:.2f}"""

    return context