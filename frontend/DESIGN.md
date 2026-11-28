# Design

<!-- impeccable:design-schema 1 -->

## World

Modern AI-product console — the register of a production SaaS/AI console (Anthropic/OpenAI consoles, Linear), not a themed metaphor. Chosen after an "Evidence Board" detective-themed direction was built and rejected as too playful for an academic submission.

## Palette

Restrained neutrals + one accent (blue). Light: `--canvas #fafafa`, `--surface #ffffff`, `--surface-2 #f4f4f5`, `--border #e4e4e7`, `--ink #18181b`, `--muted #71717a`, `--accent #2554c7`. Dark: `--canvas #0a0a0b`, `--surface #141416`, `--surface-2 #1c1c1f`, `--border #2a2a2e`, `--ink #f1f1f2`, `--muted #9a9aa2`, `--accent #5b8cf0`. Status colors: `--danger`/`--danger-soft` (fake), `--success`/`--success-soft` (real), each themed per mode. No gradients, no decorative glows.

## Typography

Geist (sans) for all UI text, Geist Mono for numeric/tabular readouts (confidence %, accuracy/F1 table). No display serif — this is an Operate surface; a workhorse sans is correct, not a compromise.

## Components

- Top header: small accent-filled icon mark + wordmark + one-line description, theme toggle (sun/moon), source link.
- Underline tabs (Analyze / Limitations / Benchmarks) — accent-colored active underline, muted inactive.
- Cards: `bg-surface`, `border border-border`, `rounded-lg`, flat (no shadow stacking, no gradients).
- `StatusBadge`: pill with a small dot, semantic success/danger soft-background + solid-text color — standard product status-badge convention.
- `ProbabilityBars`: thin rounded-full track bars, mono tabular percentages.
- `AttentionHighlight`: background-tint-by-weight highlighting using `color-mix(in srgb, var(--accent) N%, transparent)` — the model-explainability convention, not a thematic flourish.
- Benchmarks: a real `<table>`, not styled divs.

## Motion

One authored moment: the result panel fades/rises in (`animate-rise`, 0.35s) when a prediction lands. Nothing else animates. Respects `prefers-reduced-motion`.

## Theming

`data-theme="light"|"dark"` on `<html>`, set by an inline pre-hydration script (localStorage → `prefers-color-scheme` fallback) to avoid flash-of-wrong-theme. Toggle persists to `localStorage`.
