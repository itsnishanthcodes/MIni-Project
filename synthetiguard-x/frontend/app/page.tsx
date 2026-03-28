"use client";

import { useState } from "react";
import type { ChangeEvent } from "react";
import { useRouter } from "next/navigation";

import { uploadDataset } from "@/lib/api";

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [message, setMessage] = useState<string>("");
  const router = useRouter();

  const handleUpload = async () => {
    if (!file) {
      setMessage("Please choose a CSV file first.");
      return;
    }

    try {
      setIsLoading(true);
      const response = await uploadDataset(file);
      localStorage.setItem("datasetId", response.dataset_id);
      localStorage.setItem("datasetPreview", JSON.stringify(response.preview));
      localStorage.setItem("datasetColumns", JSON.stringify(response.columns));
      setMessage("Upload successful. Redirecting to dashboard...");
      setTimeout(() => router.push("/dashboard"), 500);
    } catch (error: unknown) {
      setMessage("Upload failed. Please verify backend is running and file format is valid.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <main className="grid gap-6 md:grid-cols-5">
      <section className="panel reveal rounded-3xl p-8 md:col-span-3">
        <h2 className="font-display text-2xl font-bold">Upload Real Dataset</h2>
        <p className="mt-2 text-sm text-zinc-700">
          Upload a CSV and launch the cognitive synthetic data generation pipeline.
        </p>

        <div className="mt-8 rounded-2xl border border-dashed border-zinc-400 bg-white/70 p-8">
          <input
            type="file"
            accept=".csv"
            onChange={(e: ChangeEvent<HTMLInputElement>) => setFile(e.target.files?.[0] || null)}
            className="w-full text-sm"
          />
          <button
            onClick={handleUpload}
            disabled={isLoading}
            className="mt-4 rounded-xl bg-accent px-5 py-3 font-semibold text-white transition hover:brightness-95 disabled:opacity-60"
          >
            {isLoading ? "Uploading..." : "Upload Dataset"}
          </button>
        </div>

        {message && <p className="mt-4 text-sm font-medium text-ember">{message}</p>}
      </section>

      <aside className="panel reveal rounded-3xl p-6 md:col-span-2">
        <h3 className="font-display text-xl font-semibold">Quick Notes</h3>
        <ul className="mt-4 space-y-2 text-sm text-zinc-700">
          <li>Only CSV is accepted.</li>
          <li>Use at least 100 rows for stable CTGAN training.</li>
          <li>After upload, run generation from dashboard.</li>
        </ul>
      </aside>
    </main>
  );
}
