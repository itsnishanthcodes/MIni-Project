"use client";

type LogItem = {
  role: string;
  decision: string;
  reasoning: string;
  confidence: number;
};

export default function ReasoningLogPanel({ logs }: { logs: LogItem[] }) {
  return (
    <section className="panel reveal rounded-2xl p-5">
      <h3 className="mb-4 font-display text-xl font-semibold">Agent Reasoning Trace</h3>
      <div className="space-y-3">
        {logs.map((log, idx) => (
          <div key={`${log.role}-${idx}`} className="rounded-xl border border-zinc-300 bg-white p-4">
            <div className="mb-1 flex items-center justify-between">
              <span className="rounded-full bg-zinc-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide">
                {log.role}
              </span>
              <span className="text-xs text-zinc-500">{log.decision} ({log.confidence.toFixed(2)})</span>
            </div>
            <p className="text-sm text-zinc-800">{log.reasoning}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
