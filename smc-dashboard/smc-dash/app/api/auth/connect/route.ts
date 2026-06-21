import { NextRequest, NextResponse } from 'next/server';

const BACKEND = process.env.TRADING_API_URL ?? 'http://localhost:8000';

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const res = await fetch(`${BACKEND}/api/auth/connect`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json(
      { success: false, message: 'Trading API unreachable. Start the server: uvicorn api.main:app --reload --port 8000' },
      { status: 503 }
    );
  }
}
