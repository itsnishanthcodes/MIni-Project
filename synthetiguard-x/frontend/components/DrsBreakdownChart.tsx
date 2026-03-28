"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type Components = Record<string, number>;

export default function DrsBreakdownChart({ components }: { components: Components }) {
  const chartData = Object.entries(components).map(([name, value]) => ({ name, value }));

  return (
    <section className="panel reveal rounded-2xl p-5">
      <h3 className="mb-3 font-display text-xl font-semibold">DRS Breakdown</h3>
      <div className="h-72 w-full">
        <ResponsiveContainer>
          <BarChart data={chartData} margin={{ top: 8, right: 12, left: 12, bottom: 24 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" angle={-20} textAnchor="end" height={60} />
            <YAxis domain={[0, 100]} />
            <Tooltip />
            <Bar dataKey="value" fill="#d1495b" radius={[6, 6, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
