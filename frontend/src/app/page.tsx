"use client";

import { useState } from "react";
import { AlertTriangle, Link2, ScanSearch, ShieldAlert, ShieldCheck, Sparkles } from "lucide-react";
import { predict, type ModelName, type PredictResponse } from "@/lib/api";
import { ProbabilityBars } from "@/components/ProbabilityBars";
import { AttentionText } from "@/components/AttentionText";

const MODEL_OPTIONS: { value: ModelName; label: string; accuracy: string }[] = [
  { value: "bilstm_attention", label: "BiLSTM + Attention", accuracy: "98.37%" },
  { value: "cnn", label: "TextCNN", accuracy: "98.12%" },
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
      <header className="mx-auto flex w-full max-w-5xl items-center justify-between px-6 py-8">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/15 text-primary">
            <ScanSearch size={18} />
          </div>
          <span className="font-display text-lg tracking-tight">Prism</span>
        </div>
        <a
          href="https://github.com"
          className="flex items-center gap-1.5 text-sm text-muted transition hover:text-foreground"
        >
          <Link2 size={16} />
          Source
        </a>
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col px-6 pb-24">
        <section className="animate-rise py-10 text-center sm:py-16">
          <div className="mx-auto mb-5 inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 text-xs text-muted">
            <Sparkles size={13} className="text-primary-soft" />
            Trained from scratch on 40k ISOT news articles
          </div>
          <h1 className="font-display mx-auto max-w-2xl text-4xl leading-[1.1] tracking-tight sm:text-5xl">
            See the style behind the story.
          </h1>
          <p className="mx-auto mt-4 max-w-xl text-balance text-muted">
            Prism reads an article&apos;s writing style — word choice, structure,
            tone — and estimates whether it reads like the fake or real
            articles it was trained on.
          </p>
        </section>

        <section className="animate-rise grid gap-6 lg:grid-cols-[1.2fr_1fr]">
          <div className="rounded-2xl border border-border bg-surface p-6 shadow-[0_0_0_1px_rgba(255,255,255,0.02)] sm:p-8">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Headline (optional)"
              className="w-full border-b border-border bg-transparent pb-3 text-lg font-medium outline-none placeholder:text-muted/70 focus:border-primary"
            />
            <textarea
              value={body}
              onChange={(e) => setBody(e.target.value)}
              placeholder="Paste the full text of a news article here..."
              rows={9}
              className="mt-4 w-full resize-none rounded-lg bg-transparent text-sm leading-relaxed outline-none placeholder:text-muted/70"
            />

            <div className="mt-4 flex flex-wrap items-center gap-4 border-t border-border pt-4 text-sm">
              <label className="flex items-center gap-2 text-muted">
                Model
                <select
                  value={model}
                  onChange={(e) => setModel(e.target.value as ModelName)}
                  className="rounded-md border border-border bg-surface-raised px-2 py-1 text-foreground outline-none"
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
                <span className="font-mono text-xs">{threshold.toFixed(2)}</span>
              </label>

              <button
                onClick={onAnalyze}
                disabled={loading}
                className="ml-auto rounded-lg bg-primary px-5 py-2 text-sm font-medium text-white transition hover:bg-primary-soft disabled:opacity-50"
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

          <div className="rounded-2xl border border-border bg-surface p-6 sm:p-8">
            {!result && !loading && (
              <div className="flex h-full flex-col items-center justify-center text-center text-muted">
                <ScanSearch size={28} className="mb-3 opacity-50" />
                <p className="text-sm">Results will appear here.</p>
              </div>
            )}

            {loading && (
              <div className="flex h-full flex-col items-center justify-center gap-3 text-muted">
                <div className="h-5 w-5 animate-spin rounded-full border-2 border-border border-t-primary" />
                <p className="text-sm">Running the model…</p>
              </div>
            )}

            {result && (
              <div className="animate-rise flex flex-col gap-5">
                <div className="flex items-center gap-3">
                  {result.label === "REAL" ? (
                    <ShieldCheck className="text-real" size={28} />
                  ) : (
                    <ShieldAlert className="text-fake" size={28} />
                  )}
                  <div>
                    <p
                      className={`font-display text-2xl ${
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
        </section>

        {result?.attention && result.tokens && (
          <section className="animate-rise mt-8 rounded-2xl border border-border bg-surface p-6 sm:p-8">
            <h2 className="font-display text-lg">What the model focused on</h2>
            <p className="mt-1 text-sm text-muted">
              Highlight intensity shows attention weight per word — what it
              looked at, not whether a claim is true.
            </p>
            <div className="mt-4 rounded-lg bg-surface-raised p-4">
              <AttentionText tokens={result.tokens} attention={result.attention} />
            </div>
          </section>
        )}

        <section className="mt-16 grid gap-6 sm:grid-cols-3">
          {MODEL_OPTIONS.concat({
            value: "cnn",
            label: "TF-IDF + Logistic Regression",
            accuracy: "97.01%",
          }).map((m, i) => (
            <div
              key={m.label + i}
              className="rounded-xl border border-border bg-surface p-5"
            >
              <p className="font-mono text-2xl text-primary-soft">{m.accuracy}</p>
              <p className="mt-1 text-sm text-muted">{m.label}</p>
            </div>
          ))}
        </section>

        <section className="mt-10 rounded-2xl border border-border bg-surface/60 p-6 text-sm text-muted sm:p-8">
          <h2 className="mb-2 flex items-center gap-2 font-display text-base text-foreground">
            <AlertTriangle size={16} className="text-fake" />
            About this tool and its limitations
          </h2>
          <ul className="list-disc space-y-1.5 pl-5">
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
        </section>
      </main>

      <footer className="border-t border-border py-6 text-center text-xs text-muted">
        Prism — an academic prototype. Not a fact-checking service.
      </footer>
    </div>
  );
}
