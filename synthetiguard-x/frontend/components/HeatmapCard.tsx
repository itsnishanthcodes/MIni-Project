"use client";

type Matrix = Record<string, Record<string, number>>;

export default function HeatmapCard({ title, matrix }: { title: string; matrix?: Matrix }) {
  if (!matrix || Object.keys(matrix).length === 0) {
    return <div className="panel rounded-2xl p-5">No correlation matrix available.</div>;
  }

  const rows = Object.keys(matrix);

  return (
    <div className="panel reveal rounded-2xl p-5">
      <h3 className="mb-4 font-display text-xl font-semibold">{title}</h3>
      <div className="overflow-auto">
        <table className="min-w-full border-separate border-spacing-1 text-xs">
          <thead>
            <tr>
              <th className="px-2 py-1"></th>
              {rows.map((col) => (
                <th key={col} className="px-2 py-1 text-left">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r}>
                <td className="px-2 py-1 font-semibold">{r}</td>
                {rows.map((c) => {
                  const value = matrix[r]?.[c] ?? 0;
                  const intensity = Math.min(1, Math.abs(value));
                  const bg = `rgba(11,122,117,${0.1 + intensity * 0.8})`;
                  return (
                    <td key={`${r}-${c}`} className="rounded px-2 py-1 text-white" style={{ background: bg }}>
                      {value.toFixed(2)}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
