// This is MOCK data - replace with your actual dashboard_data.json from Python export
export const mockData = {
  "generated_at": "2026-03-26T18:12:34.567890",
  "market_status": {
    "isOpen": true,
    "currentTime": "14:30:15 IST"
  },
  "backtest": {
    "totalTrades": 142,
    "winRate": 71.8,
    "profitFactor": 2.67,
    "maxDrawdown": -6.8,
    "sharpeRatio": 1.94,
    "netPnl": 87400,
    "grossPnl": 94200,
    "brokerage": 6800,
    "finalCapital": 287400,
    "setupBreakdown": {
      "OB_BULL": { "trades": 48, "winRate": 77.1, "avgPnl": 742 },
      "OB_BEAR": { "trades": 52, "winRate": 69.2, "avgPnl": 568 },
      "UNICORN": { "trades": 24, "winRate": 83.3, "avgPnl": 894 },
      "SILVER_BULLET": { "trades": 18, "winRate": 88.9, "avgPnl": 1012 }
    }
  },
  "ipda": {
    "ICICIBANK": {
      "high": 1345.50,
      "low": 1285.20,
      "current": 1312.40,
      "rangeSize": 60.30,
      "equilibrium": 1315.35,
      "premiumLine": 1330.43,
      "discountLine": 1300.28,
      "zone": "DISCOUNT",
      "pctInRange": 45.2
    },
    "RELIANCE": {
      "high": 1298.75,
      "low": 1245.10,
      "current": 1268.50,
      "rangeSize": 53.65,
      "equilibrium": 1271.93,
      "premiumLine": 1285.32,
      "discountLine": 1258.54,
      "zone": "DISCOUNT",
      "pctInRange": 43.6
    },
    "HDFCBANK": {
      "high": 1785.60,
      "low": 1715.25,
      "current": 1742.80,
      "rangeSize": 70.35,
      "equilibrium": 1750.43,
      "premiumLine": 1767.95,
      "discountLine": 1732.90,
      "zone": "DISCOUNT",
      "pctInRange": 39.1
    }
  },
  "orderBlocks": [
    {
      "stock": "ICICIBANK",
      "type": "BULL_OB",
      "top": 1315.80,
      "bottom": 1312.40,
      "time": "2026-03-24 09:45",
      "strength": 87,
      "tested": false
    },
    {
      "stock": "ICICIBANK",
      "type": "BEAR_OB",
      "top": 1328.60,
      "bottom": 1325.10,
      "time": "2026-03-24 13:15",
      "strength": 92,
      "tested": true
    },
    {
      "stock": "RELIANCE",
      "type": "BULL_OB",
      "top": 1270.50,
      "bottom": 1267.20,
      "time": "2026-03-24 09:50",
      "strength": 85,
      "tested": false
    }
  ],
  "signals": [],
  "trades": [
    { "date": "2026-02-24", "symbol": "ICICIBANK", "side": "BUY", "setup": "OB_BULL", "entry": 1315.40, "sl": 1311.85, "tp1": 1318.95, "tp2": 1322.50, "exit": 1322.35, "qty": 1126, "atr": 2.37, "gross_pnl": 7819, "brokerage": 421, "net_pnl": 7398, "result": "WIN", "equity": 207398 },
    { "date": "2026-02-25", "symbol": "RELIANCE", "side": "BUY", "setup": "UNICORN", "entry": 1269.80, "sl": 1266.45, "tp1": 1273.15, "tp2": 1276.50, "exit": 1273.10, "qty": 1194, "atr": 2.23, "gross_pnl": 3940, "brokerage": 315, "net_pnl": 3625, "result": "WIN", "equity": 211023 }
  ],
  "equityCurve": [200000, 207398, 211023, 214500, 218200, 221800, 225400, 229100, 232700, 236300, 240000, 243500, 247100, 250700, 254300, 257900, 261500, 265100, 268700, 272300, 275900, 279500, 283100, 287400],
  "news": [
    {
      "headline": "Reliance Industries Q4 Results Beat Expectations",
      "summary": "Reliance reported 15% YoY revenue growth, driven by digital services. Analysts bullish on Jio expansion.",
      "sentiment": "BUY",
      "confidence": 87,
      "timestamp": "2026-04-18T10:30:00Z",
      "source": "Economic Times"
    },
    {
      "headline": "ICICI Bank Faces Regulatory Scrutiny on Loan Defaults",
      "summary": "RBI flags rising NPA levels; management vows corrective measures but market sentiment turns cautious.",
      "sentiment": "SELL",
      "confidence": 92,
      "timestamp": "2026-04-18T09:15:00Z",
      "source": "Business Standard"
    },
    {
      "headline": "HDFC Bank Announces Dividend Hike",
      "summary": "Board approves 20% dividend increase, signaling strong profitability. Retail banking segment shines.",
      "sentiment": "BUY",
      "confidence": 78,
      "timestamp": "2026-04-18T11:45:00Z",
      "source": "Moneycontrol"
    },
    {
      "headline": "TCS Wins Major Cloud Contract from US Client",
      "summary": "Deal valued at $500M over 3 years; boosts IT services outlook amid digital transformation trends.",
      "sentiment": "BUY",
      "confidence": 94,
      "timestamp": "2026-04-18T08:20:00Z",
      "source": "Reuters"
    },
    {
      "headline": "Coal India Production Hits Record Low Due to Monsoon",
      "summary": "Output down 12% QoQ; supply chain disruptions expected to persist, pressuring energy stocks.",
      "sentiment": "SELL",
      "confidence": 85,
      "timestamp": "2026-04-18T12:10:00Z",
      "source": "Hindustan Times"
    },
    {
      "headline": "Adani Group Stocks Surge on Infrastructure Wins",
      "summary": "Multiple port and energy contracts secured; Adani Enterprises up 8% in pre-market trading.",
      "sentiment": "BUY",
      "confidence": 89,
      "timestamp": "2026-04-18T07:30:00Z",
      "source": "CNBC"
    },
    {
      "headline": "RBI Signals Rate Cut in Next Policy Review",
      "summary": "Governor hints at monetary easing; banking stocks rally on lower borrowing costs outlook.",
      "sentiment": "BUY",
      "confidence": 76,
      "timestamp": "2026-04-18T13:20:00Z",
      "source": "Bloomberg"
    },
    {
      "headline": "Tech Mahindra Faces Cybersecurity Breach",
      "summary": "Data leak affects thousands of clients; stock drops 5% as regulatory investigations begin.",
      "sentiment": "SELL",
      "confidence": 91,
      "timestamp": "2026-04-18T14:45:00Z",
      "source": "The Hindu"
    },
    {
      "headline": "NTPC Reports Record Quarterly Profits",
      "summary": "Power generation hits all-time high; government push for renewables drives growth.",
      "sentiment": "BUY",
      "confidence": 82,
      "timestamp": "2026-04-18T11:00:00Z",
      "source": "Financial Express"
    }
  ]
};
