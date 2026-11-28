"use client";

import { useState } from "react";
import { AlertTriangle, ShieldAlert, ShieldCheck } from "lucide-react";
import { predict, type ModelName, type PredictResponse } from "@/lib/api";
import { ProbabilityBars } from "@/components/ProbabilityBars";
import { AttentionText } from "@/components/AttentionText";

const MODEL_OPTIONS: { value: ModelName; label: string; accuracy: string }[] = [
  { value: "bilstm_attention", label: "BiLSTM + Attention", accuracy: "98.37%" },
  { value: "cnn", label: "TextCNN", accuracy: "98.12%" },
];

const COMPARISON = [
  { label: "TF-IDF + Logistic Regression", accuracy: "97.01%" },
  { label: "TextCNN", accuracy: "98.12%" },
  { label: "BiLSTM + Attention", accuracy: "98.37%" },
];

export default function Home() {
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
        <div className="mx-auto flex w-full max-w-4xl flex-wrap items-baseline justify-between gap-x-6 gap-y-2 px-6 py-5">
          <div className="flex items-baseline gap-3">
            <span className="font-display text-xl">Prism</span>
            <span className="text-sm text-muted">
              Estimates an article&apos;s writing style — fake-like or real-like.
            </span>
          </div>
          <a
            href="https://github.com/Swastik725/Fake_News_Detection"
            className="text-sm text-muted underline decoration-border underline-offset-4 transition hover:text-foreground hover:decoration-foreground"
          >
            Source
          </a>
        </div>
      </header>

      <main className="mx-auto w-full max-w-4xl flex-1 px-6 py-10">
        <div className="grid gap-6 lg:grid-cols-[1.15fr_1fr]">
          <div className="rounded-lg border border-border bg-surface p-6">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Headline (optional)"
              className="w-full border-b border-border bg-transparent pb-3 text-base font-medium outline-none placeholder:text-muted focus:border-primary"
            />
            <textarea
              value={body}
              onChange={(e) => setBody(e.target.value)}
              placeholder="Paste the full text of a news article here…"
              rows={10}
              className="mt-4 w-full resize-none bg-transparent text-sm leading-relaxed outline-none placeholder:text-muted"
            />

            <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-3 border-t border-border pt-4 text-sm">
              <label className="flex items-center gap-2 text-muted">
                Model
                <select
                  value={model}
                  onChange={(e) => setModel(e.target.value as ModelName)}
                  className="rounded border border-border bg-surface px-2 py-1 text-foreground outline-none focus:border-primary"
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
                  className="accent-primary"
                />
                <span className="w-10 font-mono text-xs tabular-nums">
                  {threshold.toFixed(2)}
                </span>
              </label>

              <button
                onClick={onAnalyze}
                disabled={loading}
                className="ml-auto rounded bg-primary px-4 py-1.5 text-sm font-medium text-white transition hover:bg-primary-soft disabled:cursor-not-allowed disabled:opacity-50"
              >
                {loading ? "Analyzing…" : "Analyze"}
              </button>
            </div>

            {error && (
              <p className="mt-3 flex items-center gap-1.5 text-sm text-fake">
                <AlertTriangle size={14} /> {error}
              </p>
            )}
          </div>

          <div className="rounded-lg border border-border bg-surface p-6">
            {!result && !loading && (
              <div className="flex h-full min-h-[12rem] items-center justify-center text-sm text-muted">
                Results appear here.
              </div>
            )}

            {loading && (
              <div className="flex h-full min-h-[12rem] flex-col items-center justify-center gap-3 text-muted">
                <div className="h-5 w-5 animate-spin rounded-full border-2 border-border border-t-primary" />
                <p className="text-sm">Running the model…</p>
              </div>
            )}

            {result && (
              <div className="animate-rise flex flex-col gap-5">
                <div className="flex items-center gap-3">
                  {result.label === "REAL" ? (
                    <ShieldCheck className="text-real" size={24} />
                  ) : (
                    <ShieldAlert className="text-fake" size={24} />
                  )}
                  <div>
                    <p
                      className={`text-xl font-semibold ${
                        result.label === "REAL" ? "text-real" : "text-fake"
                      }`}
                    >
                      {result.label}
                    </p>
                    <p className="text-xs text-muted">
                      {(result.confidence * 100).toFixed(1)}% confidence
                    </p>
                  </div>
                </div>

                <ProbabilityBars probReal={result.prob_real} probFake={result.prob_fake} />

                {result.truncated && (
                  <p className="text-xs text-muted">
                    Article has {result.tokens_total} words — only the first{" "}
                    {result.tokens_used} were used.
                  </p>
                )}
              </div>
            )}
          </div>
        </div>

        {result?.attention && result.tokens && (
          <div className="mt-6 rounded-lg border border-border bg-surface p-6">
            <h2 className="text-sm font-medium text-foreground">What the model focused on</h2>
            <p className="mt-1 text-xs text-muted">
              Highlight intensity is attention weight per word — what it looked
              at, not whether a claim is true.
            </p>
            <div className="mt-3 border-t border-border pt-4">
              <AttentionText tokens={result.tokens} attention={result.attention} />
            </div>
          </div>
        )}

        <div className="mt-12 grid gap-10 border-t border-border pt-8 sm:grid-cols-2">
          <div>
            <h2 className="text-sm font-medium text-foreground">Measured accuracy</h2>
            <p className="mt-1 text-xs text-muted">On the held-out ISOT test set.</p>
            <dl className="mt-4 flex flex-col gap-2">
              {COMPARISON.map((row) => (
                <div
                  key={row.label}
                  className="flex items-baseline justify-between border-b border-border py-1.5 text-sm"
                >
                  <dt className="text-muted">{row.label}</dt>
                  <dd className="font-mono tabular-nums text-foreground">{row.accuracy}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div>
            <h2 className="text-sm font-medium text-foreground">
              About this tool and its limitations
            </h2>
            <ul className="mt-4 flex flex-col gap-2 text-sm text-muted">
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
        </div>
      </main>

      <footer className="border-t border-border px-6 py-5 text-center text-xs text-muted">
        Prism is an academic prototype, not a fact-checking service.
      </footer>
    </div>
  );
}
