# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Next.js 16 (App Router) + Tailwind v4, calling a separate FastAPI backend. [inferred: not asked explicitly, read from the existing codebase]

## Users

Two audiences: (1) someone evaluating the academic project — an instructor, recruiter, or portfolio visitor — who pastes a news article to see the system work; (2) the builder themselves, iterating on it as a shipped artifact. [inferred from project framing and prior conversation, not separately confirmed]

## Product Purpose

Prism estimates whether a news article's *writing style* (word choice, structure, tone) resembles the fake or real articles in its training set. It exists to demonstrate a from-scratch BiLSTM+Attention / TextCNN classifier trained on the ISOT dataset, wrapped in a product-grade UI instead of a bare ML demo. Success is a visitor immediately understanding what it does, trusting its honesty about limits, and getting a real prediction with visible reasoning (attention weights).

## Positioning

Not a fact-checker and never claims to be one — a neighboring "AI news verifier" product could not truthfully make the same narrow, honest claim: stylometric signal only, trained on a specific (dated, US-political-heavy) dataset, with the model's own attention weights shown so the visitor can see *what* it keyed on, not just a verdict.

## Operating Context

Single-page tool: paste a headline (optional) and article body, pick a model, adjust a decision threshold, get a label, confidence, probability split, and (for the attention model) a per-word attention-weight highlight. Backed by a live FastAPI `/predict` endpoint.

## Capabilities and Constraints

- Two models: BiLSTM+Attention (98.37% test accuracy) and TextCNN (98.12%); a TF-IDF+LogReg baseline (97.01%) is reported but not selectable.
- Must keep the existing honest limitations copy: no fact-checking, no live web lookup, trained mostly on 2016-2017 US political/world news, ~40k articles.
- Backend contract is fixed (label, confidence, prob_real, prob_fake, tokens, attention, truncated) — redesign is frontend-only.

## Brand Commitments

Name "Prism" is fixed (chosen in a prior session; evokes splitting text into its visible components, not truth-verification). No logo/asset system exists yet — this is open.

## Evidence on Hand

Real, measured numbers only (no fabricated testimonials/customers): accuracy/F1 for all three models from `outputs/*_test_metrics.json`, confusion matrices and ROC curves in `outputs/`, a 31-check automated test suite (`test_system.py`). No user data or case studies exist; none should be invented.

## Product Principles

1. Honesty over hype — the UI must never imply fact-checking or certainty the model doesn't have.
2. Show the reasoning — the attention-weight visualization is core, not decorative.
3. Read as a real shipped product, not a generic ML-demo template or a generic AI-generated SaaS landing page.
4. Backend contract and existing copy are stable; only the visual system changes.
