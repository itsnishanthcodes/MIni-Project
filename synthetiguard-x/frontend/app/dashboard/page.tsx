"use client";

import { useMemo, useState } from "react";
import type { ChangeEvent } from "react";

import DrsGauge from "@/components/DrsGauge";
import DrsBreakdownChart from "@/components/DrsBreakdownChart";
import HeatmapCard from "@/components/HeatmapCard";
import ReasoningLogPanel from "@/components/ReasoningLogPanel";
import { generateSynthetic, getDownloadCsvUrl, type GenerateResponse } from "@/lib/api";

export default function DashboardPage() {
  const [targetRows, setTargetRows] = useState(1000);
  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const datasetId = useMemo(() => (typeof window !== "undefined" ? localStorage.getItem("datasetId") : null), []);

  const handleGenerate = async () => {
    if (!datasetId) {
      setError("No dataset found. Please upload first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      const data = await generateSynthetic(datasetId, targetRows);
      setResult(data);
      localStorage.setItem("latestRun", JSON.stringify(data));
    } catch (err: unknown) {
      setError("Generation is taking longer than expected or failed. Check job status and backend logs.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="space-y-6">
      <section className="panel reveal rounded-3xl p-6">
        <h2 className="font-display text-2xl font-bold">Synthetic Generation Dashboard</h2>
        <div className="mt-4 flex flex-wrap items-end gap-3">
          <label className="text-sm font-medium">
            Target Rows
            <input
              type="number"
              min={100}
              className="ml-2 rounded-lg border border-zinc-300 px-3 py-2"
              value={targetRows}
              onChange={(e: ChangeEvent<HTMLInputElement>) => setTargetRows(Number(e.target.value))}
            />
          </label>
          <button
            onClick={handleGenerate}
            disabled={loading}
            className="rounded-xl bg-accent px-5 py-3 font-semibold text-white disabled:opacity-60"
          >
            {loading ? "Running Pipeline..." : "Generate Synthetic Data"}
          </button>
        </div>
        {error && <p className="mt-3 text-sm text-ember">{error}</p>}
      </section>

      {result && (
        <>
          <section className="grid gap-6 lg:grid-cols-3">
            <DrsGauge score={result.drs_score} />
            <div className="panel reveal rounded-2xl p-6 lg:col-span-2">
              <h3 className="font-display text-xl font-semibold">Schema Insights</h3>
              <p className="mt-2 text-sm">Nodes: {result.validation_metrics.schema_insights.nodes}</p>
              <p className="text-sm">Edges: {result.validation_metrics.schema_insights.edges}</p>
              <p className="mt-2 text-sm text-zinc-700">Verdict: {result.validation_metrics.critic.verdict}</p>
            </div>
          </section>

          <section className="grid gap-6 lg:grid-cols-2">
            <HeatmapCard title="Real Data Correlation" matrix={result.validation_metrics.validation.correlation.real} />
            <HeatmapCard title="Synthetic Data Correlation" matrix={result.validation_metrics.validation.correlation.synthetic} />
          </section>

          <section className="grid gap-6 lg:grid-cols-2">
            <DrsBreakdownChart components={result.drs_breakdown} />
            <section className="panel reveal rounded-2xl p-5">
              <h3 className="mb-3 font-display text-xl font-semibold">Memory Insights</h3>
              {result.validation_metrics.memory_insights.length === 0 ? (
                <p className="text-sm text-zinc-600">No prior similar failure cases found.</p>
              ) : (
                <div className="space-y-3">
                  {result.validation_metrics.memory_insights.map((item: { case_id: string; distance: number }) => (
                    <div key={item.case_id} className="rounded-xl border border-zinc-300 bg-white p-3">
                      <p className="text-sm font-semibold">Case: {item.case_id}</p>
                      <p className="text-xs text-zinc-600">Distance: {item.distance.toFixed(4)}</p>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </section>

          <ReasoningLogPanel logs={result.agent_logs} />

          <section className="panel reveal rounded-2xl p-5">
            <div className="mb-3 flex items-center justify-between gap-3">
              <h3 className="font-display text-xl font-semibold">Synthetic Preview</h3>
              <a
                href={getDownloadCsvUrl(result.run_id)}
                className="rounded-xl bg-zinc-900 px-4 py-2 text-sm font-semibold text-white hover:bg-zinc-700"
              >
                Download CSV
              </a>
            </div>
            <div className="overflow-auto">
              <table className="min-w-full text-sm">
                <thead>
                  <tr>
                    {Object.keys(result.synthetic_data[0] || {}).map((key) => (
                      <th key={key} className="border-b border-zinc-300 px-3 py-2 text-left">
                        {key}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {result.synthetic_data.map((row: Record<string, unknown>, idx: number) => (
                    <tr key={idx}>
                      {Object.values(row).map((value: unknown, j: number) => (
                        <td key={`${idx}-${j}`} className="border-b border-zinc-200 px-3 py-2">
                          {String(value)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </main>
  );
}
