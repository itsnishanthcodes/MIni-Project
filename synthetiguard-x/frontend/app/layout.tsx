import "./globals.css";
import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "SynthetiGuard-X",
  description: "Cognitive Synthetic Data Engine",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <div className="mx-auto min-h-screen max-w-7xl px-4 py-6 md:px-8">
          <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
            <div>
              <h1 className="font-display text-3xl font-bold tracking-tight text-ink">SynthetiGuard-X</h1>
              <p className="text-sm text-zinc-700">Cognitive Synthetic Data Engine</p>
            </div>
            <nav className="flex gap-3 text-sm font-medium">
              <Link className="rounded-full border border-zinc-300 bg-white px-4 py-2 hover:border-accent" href="/">
                Upload
              </Link>
              <Link className="rounded-full border border-zinc-300 bg-white px-4 py-2 hover:border-accent" href="/dashboard">
                Dashboard
              </Link>
              <Link className="rounded-full border border-zinc-300 bg-white px-4 py-2 hover:border-accent" href="/explainability">
                Explainability
              </Link>
            </nav>
          </header>
          {children}
        </div>
      </body>
    </html>
  );
}
