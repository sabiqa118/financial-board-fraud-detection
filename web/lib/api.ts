// Talks to the FastAPI service. Only used on the server (pages and actions),
// so the API address is never sent to the browser.

const API_URL = process.env.API_URL ?? "http://localhost:8000";

// Types (match api/main.py)

export type Tier = "low" | "review" | "high";
export type Status = "history" | "scored" | "pending_review" | "confirmed" | "reported_fraud";

export type Reason = { feature: string; impact: number; text: string };

export type Transaction = {
  id: number;
  customer_id: number;
  trans_num: string | null;
  trans_time: string;
  amt: number;
  category: string;
  merchant: string;
  is_fraud_label: number | null;
  score: number | null;
  tier: Tier | null;
  reasons: Reason[] | null;
  model_version: string | null;
  status: Status;
};

export type ReplayResult = Transaction & { dataset_label: number | null };

export type CustomerListItem = {
  id: number;
  first_name: string;
  last_name: string;
  card_last4: string;
  city: string | null;
  state: string | null;
  pending_reviews: number;
  queued: number;
};

export type Summary = {
  customer: Pick<CustomerListItem, "id" | "first_name" | "last_name" | "card_last4" | "city" | "state">;
  as_of: string;
  by_category: { category: string; total: number; n: number }[];
  by_month: { month: string; total: number; n: number }[];
};

type TierMetrics = { precision: number; recall: number; f1: number; flagged_share: number };
type ModelMetrics = {
  pr_auc: number;
  block: TierMetrics;
  review: TierMetrics;
  thresholds: { block: number; review: number };
};

export type ModelInfo = {
  thresholds: { model_version: string; block: number; review: number; review_target_recall: number };
  metrics: {
    model_version: string;
    v1: ModelMetrics;
    v2: ModelMetrics;
    feature_importance_v2: Record<string, number>;
  };
  pr_curve: { precision: number[]; recall: number[] };
};

// Requests

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...init, cache: "no-store" });
  } catch {
    throw new Error(`Cannot reach the API at ${API_URL}. Is uvicorn running?`);
  }
  if (!response.ok) {
    const body = await response.text();
    throw new Error(`API ${response.status} on ${path}: ${body}`);
  }
  return response.json() as Promise<T>;
}

export const getCustomers = () => request<CustomerListItem[]>("/customers");
export const getSummary = (id: number) => request<Summary>(`/customers/${id}/summary`);
export const getModelInfo = () => request<ModelInfo>("/model");

export const getTransactions = (id: number, limit = 50) =>
  request<Transaction[]>(`/customers/${id}/transactions?limit=${limit}`);

export const getAlerts = (id: number) =>
  request<Transaction[]>(`/customers/${id}/transactions?flagged_only=true&limit=100`).then((rows) =>
    rows.filter((t) => t.status === "pending_review"),
  );

export const postReplayNext = (id: number) =>
  request<ReplayResult>(`/demo/customers/${id}/next`, { method: "POST" });

export const postFeedback = (transactionId: number, wasMe: boolean) =>
  request<Transaction>(`/transactions/${transactionId}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ was_me: wasMe }),
  });