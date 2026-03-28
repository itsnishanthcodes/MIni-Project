"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type FeatureScore = { feature: string; score: number };

export default function FeatureImportanceChart({ data }: { data: FeatureScore[] }) {
  return (
    <div className="panel reveal rounded-2xl p-5">
      <h3 className="mb-4 font-display text-xl font-semibold">Feature Importance (SHAP)</h3>
      <div className="h-72 w-full">
        <ResponsiveContainer>
          <BarChart data={data.slice(0, 10)} layout="vertical" margin={{ top: 8, right: 16, left: 16, bottom: 8 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis type="number" />
            <YAxis dataKey="feature" type="category" width={120} />
            <Tooltip />
            <Bar dataKey="score" fill="#0b7a75" radius={[4, 4, 4, 4]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
