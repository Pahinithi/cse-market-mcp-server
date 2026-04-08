import json
import sys
import os

# Add 'src' directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import mcp.types as types
from mcp.server import Server
from mcp.server.stdio import stdio_server

from cse_mcp.data.cse_api import (
    get_company_info,
    get_market_summary,
    get_all_sectors,
    get_chart_data,
    get_top_gainers,
    get_top_losers,
    get_top_volume,
)
from cse_mcp.data.tv_api import (
    get_indicators,
    get_bulk_indicators,
    screen_by_recommendation,
    screen_by_rsi,
    INTERVAL_MAP,
)

app = Server("cse-market-mcp")


def ok(data) -> list:
    return [types.TextContent(type="text", text=json.dumps(data, indent=2))]


def fail(msg: str) -> list:
    return [types.TextContent(type="text", text=json.dumps({"error": msg}))]


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="get_stock_price",
            description=(
                "Get real-time price, change percentage, and market cap for a "
                "CSE-listed stock. Returns last traded price and timestamp. "
                "Example symbol: LOLC.N0000, JKH.N0000, COMB.N0000"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": "CSE stock symbol e.g. LOLC.N0000",
                    }
                },
                "required": ["symbol"],
            },
        ),
        types.Tool(
            name="get_market_summary",
            description=(
                "Get today's CSE market summary including ASPI and S&P SL20 "
                "index values, change, turnover, and volume."
            ),
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="get_sectors",
            description=(
                "Get performance data for all CSE sectors including index value, "
                "percentage change, turnover, and volume."
            ),
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="get_chart_data",
            description=(
                "Get historical OHLCV (open, high, low, close, volume) candlestick "
                "data for a CSE stock. Useful for trend analysis and charting."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": "CSE stock symbol e.g. LOLC.N0000",
                    },
                    "period": {
                        "type": "string",
                        "description": "Period: 1D, 1W, 1M, 3M, 6M, 1Y",
                        "enum": ["1D", "1W", "1M", "3M", "6M", "1Y"],
                        "default": "1M",
                    },
                },
                "required": ["symbol"],
            },
        ),
        types.Tool(
            name="get_top_gainers",
            description=(
                "Get today's top gaining stocks on the CSE by percentage change."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of stocks to return (default 10, max 50)",
                        "default": 10,
                    }
                },
            },
        ),
        types.Tool(
            name="get_top_losers",
            description=(
                "Get today's top losing stocks on the CSE by percentage change."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of stocks to return (default 10, max 50)",
                        "default": 10,
                    }
                },
            },
        ),
        types.Tool(
            name="get_top_volume",
            description=(
                "Get today's most actively traded stocks on the CSE by volume."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of stocks to return (default 10, max 50)",
                        "default": 10,
                    }
                },
            },
        ),
        types.Tool(
            name="get_technical_indicators",
            description=(
                "Get full technical analysis for a CSE stock from TradingView. "
                "Includes RSI, MACD, Bollinger Bands, EMA, SMA, ADX, Stochastic, "
                "CCI, and overall buy/sell/neutral recommendation."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": "CSE stock symbol e.g. LOLC.N0000",
                    },
                    "interval": {
                        "type": "string",
                        "description": "Timeframe: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d, 1w, 1M",
                        "default": "1d",
                    },
                },
                "required": ["symbol"],
            },
        ),
        types.Tool(
            name="get_bulk_indicators",
            description=(
                "Get summary-level technical indicators (RSI, MACD, recommendation) "
                "for multiple CSE stocks at once. Efficient for comparing stocks."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "symbols": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of CSE symbols e.g. ['LOLC.N0000', 'JKH.N0000']",
                    },
                    "interval": {
                        "type": "string",
                        "description": "Timeframe: 1d, 1w, 1M etc.",
                        "default": "1d",
                    },
                },
                "required": ["symbols"],
            },
        ),
        types.Tool(
            name="screen_by_recommendation",
            description=(
                "Filter a list of CSE stocks by TradingView recommendation signal. "
                "Useful for finding all BUY or SELL stocks in a watchlist."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "symbols": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of CSE symbols to screen",
                    },
                    "recommendation": {
                        "type": "string",
                        "description": "Signal to filter by",
                        "enum": ["BUY", "STRONG_BUY", "SELL", "STRONG_SELL", "NEUTRAL"],
                    },
                    "interval": {
                        "type": "string",
                        "description": "Timeframe: 1d, 1w, 1M",
                        "default": "1d",
                    },
                },
                "required": ["symbols", "recommendation"],
            },
        ),
        types.Tool(
            name="screen_by_rsi",
            description=(
                "Filter a list of CSE stocks by RSI range. "
                "RSI below 30 indicates oversold (potential buy). "
                "RSI above 70 indicates overbought (potential sell)."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "symbols": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of CSE symbols to screen",
                    },
                    "min_rsi": {
                        "type": "number",
                        "description": "Minimum RSI value (default 0)",
                        "default": 0,
                    },
                    "max_rsi": {
                        "type": "number",
                        "description": "Maximum RSI value (default 100)",
                        "default": 100,
                    },
                    "interval": {
                        "type": "string",
                        "description": "Timeframe: 1d, 1w, 1M",
                        "default": "1d",
                    },
                },
                "required": ["symbols"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list:

    if name == "get_stock_price":
        symbol = arguments.get("symbol", "").strip().upper()
        if not symbol:
            return fail("symbol is required")
        data, error = get_company_info(symbol)
        return fail(error) if error else ok(data)

    if name == "get_market_summary":
        data, error = get_market_summary()
        return fail(error) if error else ok(data)

    if name == "get_sectors":
        data, error = get_all_sectors()
        return fail(error) if error else ok(data)

    if name == "get_chart_data":
        symbol = arguments.get("symbol", "").strip().upper()
        period = arguments.get("period", "1M")
        if not symbol:
            return fail("symbol is required")
        data, error = get_chart_data(symbol, period)
        return fail(error) if error else ok(data)

    if name == "get_top_gainers":
        limit = min(int(arguments.get("limit", 10)), 50)
        data, error = get_top_gainers(limit)
        return fail(error) if error else ok(data)

    if name == "get_top_losers":
        limit = min(int(arguments.get("limit", 10)), 50)
        data, error = get_top_losers(limit)
        return fail(error) if error else ok(data)

    if name == "get_top_volume":
        limit = min(int(arguments.get("limit", 10)), 50)
        data, error = get_top_volume(limit)
        return fail(error) if error else ok(data)

    if name == "get_technical_indicators":
        symbol = arguments.get("symbol", "").strip().upper()
        interval = arguments.get("interval", "1d")
        if not symbol:
            return fail("symbol is required")
        data, error = get_indicators(symbol, interval)
        return fail(error) if error else ok(data)

    if name == "get_bulk_indicators":
        symbols = [s.strip().upper() for s in arguments.get("symbols", [])]
        interval = arguments.get("interval", "1d")
        if not symbols:
            return fail("symbols list is required")
        data, error = get_bulk_indicators(symbols, interval)
        return fail(error) if error else ok(data)

    if name == "screen_by_recommendation":
        symbols = [s.strip().upper() for s in arguments.get("symbols", [])]
        recommendation = arguments.get("recommendation", "BUY")
        interval = arguments.get("interval", "1d")
        if not symbols:
            return fail("symbols list is required")
        data, error = screen_by_recommendation(symbols, recommendation, interval)
        return fail(error) if error else ok(data)

    if name == "screen_by_rsi":
        symbols = [s.strip().upper() for s in arguments.get("symbols", [])]
        min_rsi = float(arguments.get("min_rsi", 0))
        max_rsi = float(arguments.get("max_rsi", 100))
        interval = arguments.get("interval", "1d")
        if not symbols:
            return fail("symbols list is required")
        data, error = screen_by_rsi(symbols, min_rsi, max_rsi, interval)
        return fail(error) if error else ok(data)

    return fail(f"Unknown tool: {name}")


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
