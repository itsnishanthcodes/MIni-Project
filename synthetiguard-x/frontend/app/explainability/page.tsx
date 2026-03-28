"use client";

import { useEffect, useState } from "react";

import FeatureImportanceChart from "@/components/FeatureImportanceChart";
import { explainRow, type GenerateResponse, type RowExplainResponse } from "@/lib/api";

export default function ExplainabilityPage() {
  const [result, setResult] = useState<GenerateResponse | null>(null);
  const [rowId, setRowId] = useState<number>(0);
  const [rowDetail, setRowDetail] = useState<RowExplainResponse | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const raw = localStorage.getItem("latestRun");
    if (raw) {
      setResult(JSON.parse(raw));
    }
  }, []);

  if (!result) {
    return (
      <main className="panel reveal rounded-2xl p-6">
        <h2 className="font-display text-2xl font-bold">Explainability</h2>
        <p className="mt-2 text-sm text-zinc-700">Run generation from dashboard to view SHAP insights.</p>
      </main>
    );
  }

  return (
    <main className="space-y-6">
      <section className="panel reveal rounded-2xl p-6">
        <h2 className="font-display text-2xl font-bold">Model Explainability</h2>
        <p className="mt-2 text-sm text-zinc-700">{result.explanations.narrative}</p>
      </section>

      <FeatureImportanceChart data={result.explanations.feature_importance} />

      <section className="panel reveal rounded-2xl p-6">
        <h3 className="font-display text-xl font-semibold">Row-Level Explanations</h3>
        <div className="mt-3 flex items-end gap-3">
          <label className="text-sm">
            Row ID
            <input
              type="number"
              value={rowId}
              onChange={(e) => setRowId(Number(e.target.value))}
              className="ml-2 rounded-lg border border-zinc-300 px-3 py-2"
            />
          </label>
          <button
            className="rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-white"
            onClick={async () => {
              try {
                const response = await explainRow(result.run_id, rowId);
                setRowDetail(response);
                setError("");
              } catch {
                setError("Unable to fetch row explanation from API.");
              }
            }}
          >
            Explain Row
          </button>
        </div>
        {error && <p className="mt-2 text-sm text-ember">{error}</p>}

        <div className="mt-3 space-y-3">
          {result.explanations.row_explanations.map((row) => (
            <div key={row.row_index} className="rounded-xl border border-zinc-300 bg-white p-4">
              <p className="font-semibold">Row #{row.row_index}</p>
              <ul className="mt-2 space-y-1 text-sm text-zinc-700">
                {row.top_contributors.map((item) => (
                  <li key={`${row.row_index}-${item.feature}`}>
                    {item.feature}: {item.shap_value.toFixed(4)}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        {rowDetail && (
          <div className="mt-4 rounded-xl border border-amber-300 bg-amber-50 p-4">
            <p className="font-semibold">API Drill-down (Row {rowDetail.row_id})</p>
            <p className="mt-2 text-sm text-zinc-700">{rowDetail.explanation.llm_explanation}</p>
          </div>
        )}
      </section>
    </main>
  );
}
