"use client";

import { useState } from "react";
import { AlertTriangle, ScanSearch } from "lucide-react";
import { predict, type ModelName, type PredictResponse } from "@/lib/api";
import { ProbabilityBars } from "@/components/ProbabilityBars";
import { AttentionHighlight } from "@/components/AttentionHighlight";
import { StatusBadge } from "@/components/StatusBadge";
import { ThemeToggle } from "@/components/ThemeToggle";

const MODEL_OPTIONS: { value: ModelName; label: string }[] = [
  { value: "bilstm_attention", label: "BiLSTM + Attention" },
  { value: "cnn", label: "TextCNN" },
];

const COMPARISON = [
  { label: "TF-IDF + Logistic Regression", accuracy: "97.01%", f1: "97.19%" },
  { label: "TextCNN", accuracy: "98.12%", f1: "98.23%" },
  { label: "BiLSTM + Attention", accuracy: "98.37%", f1: "98.46%" },
];

const TABS = [
  { id: "analyze", label: "Analyze" },
  { id: "limitations", label: "Limitations" },
  { id: "benchmarks", label: "Benchmarks" },
] as const;

type TabId = (typeof TABS)[number]["id"];

export default function Home() {
  const [tab, setTab] = useState<TabId>("analyze");
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [model, setModel] = useState<ModelName>("bilstm_attention");
  const [threshold, setThreshold] = useState(0.5);
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onAnalyze() {
    setError(null);
    if (body.trim().length < 20) {
      setError("Paste a longer article — at least a few sentences.");
      return;
    }
    setLoading(true);
    setResult(null);
    try {
      const res = await predict(title, body, model, threshold);
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-border">
        <div className="mx-auto flex w-full max-w-5xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 items-center justify-center rounded-md bg-accent text-accent-ink">
              <ScanSearch size={15} />
            </div>
            <div className="leading-tight">
              <p className="text-sm font-semibold text-ink">Prism</p>
              <p className="text-[0.7rem] text-muted">Stylometric news analysis</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <a
              href="https://github.com/Swastik725/Fake_News_Detection"
              className="text-sm text-muted transition hover:text-ink"
            >
              Source
            </a>
            <ThemeToggle />
          </div>
        </div>
      </header>

      <nav className="border-b border-border">
        <div className="mx-auto flex w-full max-w-5xl gap-6 px-6">
          {TABS.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`border-b-2 py-3 text-sm font-medium transition ${
                tab === t.id
                  ? "border-accent text-ink"
                  : "border-transparent text-muted hover:text-ink"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </nav>

      <main className="mx-auto w-full max-w-5xl flex-1 px-6 py-8">
        {tab === "analyze" && (
          <div className="grid gap-5 lg:grid-cols-2">
            <div className="rounded-lg border border-border bg-surface p-5">
              <label className="mb-3 block text-xs font-medium uppercase tracking-wide text-muted">
                Article
              </label>
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Headline (optional)"
                className="w-full rounded-md border border-border bg-canvas px-3 py-2 text-sm text-ink outline-none placeholder:text-muted focus:border-accent"
              />
              <textarea
                value={body}
                onChange={(e) => setBody(e.target.value)}
                placeholder="Paste the full text of a news article here…"
                rows={10}
                className="mt-3 w-full resize-none rounded-md border border-border bg-canvas px-3 py-2.5 text-sm leading-relaxed text-ink outline-none placeholder:text-muted focus:border-accent"
              />

              <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-3 text-sm">
                <label className="flex items-center gap-2 text-muted">
                  Model
                  <select
                    value={model}
                    onChange={(e) => setModel(e.target.value as ModelName)}
                    className="rounded-md border border-border bg-canvas px-2 py-1.5 text-ink outline-none focus:border-accent"
                  >
                    {MODEL_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </label>

                <label className="flex items-center gap-2 text-muted">
                  Threshold
                  <input
                    type="range"
                    min={0.3}
                    max={0.7}
                    step={0.01}
                    value={threshold}
                    onChange={(e) => setThreshold(Number(e.target.value))}
                    className="accent-accent"
                  />
                  <span className="w-10 font-mono text-xs tabular-nums">{threshold.toFixed(2)}</span>
                </label>
              </div>

              <button
                onClick={onAnalyze}
                disabled={loading}
                className="mt-4 w-full rounded-md bg-accent py-2 text-sm font-medium text-accent-ink transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {loading ? "Analyzing…" : "Analyze article"}
              </button>

              {error && (
                <p className="mt-3 flex items-center gap-1.5 text-sm text-danger">
                  <AlertTriangle size={14} /> {error}
                </p>
              )}
            </div>

            <div className="rounded-lg border border-border bg-surface p-5">
              <label className="mb-3 block text-xs font-medium uppercase tracking-wide text-muted">
                Result
              </label>

              {!result && !loading && (
                <div className="flex h-[22rem] items-center justify-center text-sm text-muted">
                  Submit an article to see a prediction.
                </div>
              )}

              {loading && (
                <div className="flex h-[22rem] flex-col items-center justify-center gap-3 text-muted">
                  <div className="h-5 w-5 animate-spin rounded-full border-2 border-border border-t-accent" />
                  <p className="text-sm">Running the model…</p>
                </div>
              )}

              {result && (
                <div className="animate-rise flex flex-col gap-5">
                  <div className="flex items-center justify-between">
                    <StatusBadge label={result.label} />
                    <span className="font-mono text-sm tabular-nums text-muted">
                      {(result.confidence * 100).toFixed(1)}% confidence
                    </span>
                  </div>

                  <ProbabilityBars probReal={result.prob_real} probFake={result.prob_fake} />

                  {result.truncated && (
                    <p className="text-xs text-muted">
                      Article has {result.tokens_total} words — only the first{" "}
                      {result.tokens_used} were used.
                    </p>
                  )}

                  {result.attention && result.tokens && (
                    <div className="border-t border-border pt-4">
                      <p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted">
                        Attention weights
                      </p>
                      <div className="max-h-56 overflow-y-auto rounded-md bg-surface-2 p-3">
                        <AttentionHighlight tokens={result.tokens} attention={result.attention} />
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        )}

        {tab === "limitations" && (
          <div className="max-w-2xl rounded-lg border border-border bg-surface p-6">
            <h2 className="text-sm font-semibold text-ink">About this tool and its limitations</h2>
            <ul className="mt-4 flex flex-col gap-3 text-sm text-muted">
              <li>
                Trained on ~40,000 English news articles (ISOT dataset, mostly
                2016–2017 US political/world news) — it measures linguistic
                style, not facts.
              </li>
              <li>
                No live fact-checking: it does not search the web or verify
                names, dates, or quotes.
              </li>
              <li>
                Will not generalize well to other languages, satire, or very
                short snippets.
              </li>
              <li>Treat the output as one weak signal, never a verdict.</li>
            </ul>
          </div>
        )}

        {tab === "benchmarks" && (
          <div className="max-w-2xl rounded-lg border border-border bg-surface p-6">
            <h2 className="text-sm font-semibold text-ink">Measured accuracy</h2>
            <p className="mt-1 text-xs text-muted">On the held-out ISOT test set (8,117 articles).</p>
            <table className="mt-4 w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs uppercase tracking-wide text-muted">
                  <th className="pb-2 font-medium">Model</th>
                  <th className="pb-2 text-right font-medium">Accuracy</th>
                  <th className="pb-2 text-right font-medium">F1</th>
                </tr>
              </thead>
              <tbody>
                {COMPARISON.map((row) => (
                  <tr key={row.label} className="border-b border-border last:border-0">
                    <td className="py-2.5 text-ink">{row.label}</td>
                    <td className="py-2.5 text-right font-mono tabular-nums text-ink">{row.accuracy}</td>
                    <td className="py-2.5 text-right font-mono tabular-nums text-ink">{row.f1}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>

      <footer className="border-t border-border px-6 py-5 text-center text-xs text-muted">
        Prism is an academic prototype, not a fact-checking service.
      </footer>
    </div>
  );
}
