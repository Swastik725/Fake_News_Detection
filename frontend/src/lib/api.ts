export type ModelName = "bilstm_attention" | "cnn";

export type PredictResponse = {
  label: "FAKE" | "REAL";
  confidence: number;
  prob_real: number;
  prob_fake: number;
  tokens_used: number;
  tokens_total: number;
  truncated: boolean;
  tokens?: string[];
  attention?: number[];
};

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function predict(
  title: string,
  body: string,
  model: ModelName,
  threshold: number,
): Promise<PredictResponse> {
  const res = await fetch(`${API_BASE}/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, body, model, threshold }),
  });

  if (!res.ok) {
    const detail = await res.json().catch(() => null);
    throw new Error(detail?.detail ?? `Request failed (${res.status})`);
  }

  return res.json();
}
