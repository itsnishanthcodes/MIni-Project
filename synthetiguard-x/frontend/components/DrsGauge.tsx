"use client";

export default function DrsGauge({ score }: { score: number }) {
  const angle = Math.max(0, Math.min(180, (score / 100) * 180));
  const color = score >= 80 ? "#0b7a75" : score >= 60 ? "#f59e0b" : "#d1495b";

  return (
    <div className="panel reveal rounded-2xl p-6">
      <h3 className="mb-4 font-display text-xl font-semibold">Data Reality Score</h3>
      <div className="relative mx-auto h-28 w-56 overflow-hidden">
        <div className="absolute inset-x-0 bottom-0 h-56 w-56 rounded-full border-[16px] border-zinc-200" />
        <div
          className="absolute inset-x-0 bottom-0 h-56 w-56 rounded-full border-[16px] border-transparent"
          style={{ borderTopColor: color, transform: `rotate(${angle - 90}deg)`, transformOrigin: "bottom center" }}
        />
      </div>
      <p className="mt-2 text-center text-4xl font-bold" style={{ color }}>
        {score.toFixed(1)}
      </p>
    </div>
  );
}
