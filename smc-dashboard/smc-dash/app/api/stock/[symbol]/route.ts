import { NextRequest, NextResponse } from 'next/server';

const BACKEND = process.env.TRADING_API_URL ?? 'http://localhost:8000';

export async function GET(
  _req: NextRequest,
  { params }: { params: { symbol: string } }
) {
  const symbol = params.symbol.toUpperCase();
  try {
    const res = await fetch(`${BACKEND}/api/stock/${symbol}/connect`, {
      next: { revalidate: 0 },
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      return NextResponse.json(err, { status: res.status });
    }
    const data = await res.json();
    return NextResponse.json(data);
  } catch {
    return NextResponse.json(
      { error: 'Trading API unreachable. Start the FastAPI server: uvicorn api.main:app --reload --port 8000' },
      { status: 503 }
    );
  }
}
