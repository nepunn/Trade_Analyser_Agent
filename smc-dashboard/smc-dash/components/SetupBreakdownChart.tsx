'use client';

import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { mockData } from '@/lib/mockData';

export default function SetupBreakdownChart() {
  const data = Object.entries(mockData.backtest.setupBreakdown).map(([name, stats]) => ({
    name,
    value: stats.trades,
    winRate: stats.winRate,
    avgPnl: stats.avgPnl,
  }));

  const COLORS = ['#a7f3d0', '#a5b4fc', '#fed7aa', '#c7d2fe'];

  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            labelLine={false}
            outerRadius={80}
            fill="#8884d8"
            dataKey="value"
            label={({ name, value }) => `${name}: ${value}`}
          >
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip 
            contentStyle={{
              backgroundColor: '#0f172a',
              border: '1px solid #22c55e',
              borderRadius: '8px',
              fontSize: '12px',
            }}
            formatter={(value, name, props: any) => {
              const { winRate, avgPnl } = props.payload;
              return [
                <div key="tooltip" className="space-y-1">
                  <div>{value} trades</div>
                  <div>Win Rate: {winRate.toFixed(1)}%</div>
                  <div>Avg P&L: ₹{avgPnl}</div>
                </div>,
                name
              ];
            }}
          />
          <Legend 
            verticalAlign="bottom"
            height={36}
            iconType="circle"
            formatter={(value) => value}
            wrapperStyle={{ fontSize: '11px', color: '#94a3b8' }}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
