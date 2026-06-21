import { NextResponse } from 'next/server';

const BACKEND = process.env.TRADING_API_URL ?? 'http://localhost:8000';

export async function POST() {
  try {
    const res = await fetch(`${BACKEND}/api/auth/disconnect`, { method: 'POST' });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json({ success: false, message: 'Trading API unreachable.' }, { status: 503 });
  }
}
