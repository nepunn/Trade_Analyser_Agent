'use client';

import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { mockData } from '@/lib/mockData';

export default function EquityCurveChart() {
  const data = mockData.equityCurve.map((equity, index) => ({
    index,
    equity,
  }));

  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis 
            dataKey="index" 
            stroke="#64748b"
            fontSize={11}
            tickFormatter={(value) => value === 0 ? 'Start' : value}
          />
          <YAxis 
            stroke="#64748b"
            fontSize={11}
            tickFormatter={(value) => `₹${(value / 1000).toFixed(0)}K`}
          />
          <Tooltip 
            contentStyle={{
              backgroundColor: '#0f172a',
              border: '1px solid #22c55e',
              borderRadius: '8px',
              fontSize: '12px',
            }}
            labelStyle={{ color: '#e2e8f0' }}
            itemStyle={{ color: '#22c55e' }}
            formatter={(value: number) => [`₹${value.toLocaleString()}`, 'Portfolio Value']}
          />
          <Line 
            type="monotone" 
            dataKey="equity" 
            stroke="#22c55e" 
            strokeWidth={3}
            dot={false}
            activeDot={{ r: 6, fill: '#22c55e' }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
