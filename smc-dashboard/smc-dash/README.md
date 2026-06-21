# SMC Equity Trading Dashboard

A Next.js dashboard for visualizing Smart Money Concepts (SMC) trading strategy backtest results and live market data.

## 🎯 Features

### 3 Main Tabs:

1. **HOME** - Welcome screen with:
   - Live clock and market status
   - Session bias (bullish/bearish probability)
   - Quick stats (Win Rate, Profit Factor, Net P&L, Max Drawdown)
   - Risk management summary

2. **ARENA** - Real-time trading data:
   - IPDA Dealing Ranges for ICICIBANK, RELIANCE, HDFCBANK
   - Active Order Blocks (Bull/Bear zones)
   - Recent trade log (last 15 trades)

3. **ABOUT** - Strategy information:
   - ICT framework concepts (IPDA, FVG, OB, MS)
   - Trading setups (Unicorn, Silver Bullet, OB Only)
   - Kill Zone timeline
   - Backtest performance metrics
   - Equity curve & setup breakdown charts
   - Risk management protocol

## 📦 Tech Stack

- **Framework:** Next.js 14 (App Router)
- **Language:** TypeScript
- **Styling:** Tailwind CSS
- **Charts:** Recharts
- **Fonts:** Inter + JetBrains Mono (Google Fonts)

## 🚀 Setup Instructions

### Prerequisites

- Node.js 18+ installed
- Your Python backtest data exported as JSON

### Step 1: Install Dependencies

```bash
npm install
```

### Step 2: Export Python Data

Add this to your Python notebook/script:

```python
# At the end of your backtest, after running:
# bt = Backtester(groww)
# results = bt.run(symbol="ICICIBANK", from_date="2024-10-01")

from export_to_json import export_dashboard_data

# Get IPDA for all stocks
ipda_engine = IPDAEngine(groww)
ipda_dict = {stock: ipda_engine.get_dealing_range(stock) for stock in Config.STOCKS}

# Get current order blocks
smc = SMCEngine()
# Fetch latest data and detect OBs
# obs = smc.detect_order_blocks(df)

# Export to JSON
export_dashboard_data(
    backtest_results=results,
    ipda_data_dict=ipda_dict,
    order_blocks=obs,  # or [] if not available
    signals=None       # or current live signals
)
```

This generates `dashboard_data.json`.

### Step 3: Add Your Data

Copy `dashboard_data.json` to the dashboard:

```bash
cp dashboard_data.json smc-dashboard/public/
```

Then update `lib/mockData.ts` to load your real data:

```typescript
// Replace mockData import with:
export async function getData() {
  const res = await fetch('/dashboard_data.json');
  return res.json();
}
```

Or simply replace the mockData object with your JSON content.

### Step 4: Run Development Server

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000)

## 📁 Project Structure

```
smc-dashboard/
├── app/
│   ├── page.tsx          # HOME tab
│   ├── arena/
│   │   └── page.tsx      # ARENA tab
│   ├── about/
│   │   └── page.tsx      # ABOUT tab
│   ├── layout.tsx        # Root layout
│   └── globals.css       # Global styles
├── components/
│   ├── Header.tsx        # Header with clock & status
│   ├── Navigation.tsx    # 3-tab navigation
│   ├── EquityCurveChart.tsx
│   └── SetupBreakdownChart.tsx
├── lib/
│   ├── types.ts          # TypeScript types
│   └── mockData.ts       # Data source (replace with real data)
└── public/               # Static files (put dashboard_data.json here)
```

## 🔄 Updating Data

To refresh with new backtest results:

1. Run your Python backtest
2. Export new JSON using `export_to_json.py`
3. Copy `dashboard_data.json` to `public/`
4. Restart dev server (or use hot reload)

## 🚢 Deployment

### Deploy to Vercel (Recommended)

1. Push your code to GitHub
2. Import on [vercel.com](https://vercel.com)
3. Vercel auto-detects Next.js
4. Deploy!

### Manual Build

```bash
npm run build
npm start
```

## 📊 Data Format

Your `dashboard_data.json` must match this structure:

```json
{
  "generated_at": "ISO timestamp",
  "market_status": {
    "isOpen": boolean,
    "currentTime": "HH:MM:SS IST"
  },
  "backtest": {
    "totalTrades": number,
    "winRate": number,
    "profitFactor": number,
    "maxDrawdown": number,
    "sharpeRatio": number,
    "netPnl": number,
    "setupBreakdown": {
      "SETUP_NAME": { "trades": number, "winRate": number, "avgPnl": number }
    }
  },
  "ipda": {
    "STOCK_NAME": {
      "high": number,
      "low": number,
      "current": number,
      "zone": "PREMIUM" | "DISCOUNT" | "EQUILIBRIUM",
      ...
    }
  },
  "orderBlocks": [...],
  "trades": [...],
  "equityCurve": [...]
}
```

See `lib/types.ts` for full TypeScript definitions.

## 🎨 Customization

### Colors

Edit `tailwind.config.ts`:

```typescript
colors: {
  mint: { /* green shades */ },
  rose: { /* red shades */ },
}
```

### Fonts

Change in `app/layout.tsx`:

```typescript
const inter = Inter({ subsets: ["latin"] });
const jetbrains = JetBrains_Mono({ subsets: ["latin"] });
```

### Kill Zone Times

Update in HOME page or create a config file.

## 🐛 Troubleshooting

**Problem:** Charts not displaying  
**Solution:** Make sure `recharts` is installed: `npm install recharts`

**Problem:** TypeScript errors  
**Solution:** Run `npm run build` to check for type errors

**Problem:** Data not loading  
**Solution:** Check `dashboard_data.json` is in `public/` and matches the schema

## 📝 License

MIT

## 🤝 Credits

Built for SMC Equity Trading System using ICT (Inner Circle Trader) methodology for NSE Cash segment.
