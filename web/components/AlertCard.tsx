"use client";

import { useState, useTransition } from "react";
import { answerAlert } from "@/app/actions";
import type { Transaction } from "@/lib/api";
import { categoryLabel, formatDateTime, formatMoney, merchantLabel } from "@/lib/format";

export function AlertCard({ transaction: t }: { transaction: Transaction }) {
  const [pending, startTransition] = useTransition();
  const [error, setError] = useState<string | null>(null);

  const answer = (wasMe: boolean) =>
    startTransition(async () => {
      try {
        setError(null);
        await answerAlert(t.id, wasMe);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Could not save your answer");
      }
    });

  const high = t.tier === "high";

  return (
    <article className={`rounded-xl border p-5 ${high ? "border-danger/50 bg-danger/5" : "border-warn/50 bg-warn/5"}`}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-lg font-semibold">Is this you?</h3>
        <span className={`text-xs font-medium uppercase tracking-widest ${high ? "text-danger" : "text-warn"}`}>
          {high ? "High risk" : "Needs review"} · score {t.score?.toFixed(3)}
        </span>
      </div>

      <p className="mt-2">
        <span className="text-2xl font-semibold tabular-nums">{formatMoney(t.amt)}</span>{" "}
        <span className="text-muted">
          at {merchantLabel(t.merchant)} · {categoryLabel(t.category)} · {formatDateTime(t.trans_time)}
        </span>
      </p>

      {t.reasons && t.reasons.length > 0 && (
        <ul className="mt-3 list-disc space-y-1 pl-5 text-sm">
          {t.reasons.map((r) => (
            <li key={r.feature}>{r.text}</li>
          ))}
        </ul>
      )}

      <div className="mt-4 flex flex-wrap gap-2">
        <button
          onClick={() => answer(true)}
          disabled={pending}
          className="rounded-lg border border-line px-4 py-2 text-sm hover:border-accent disabled:opacity-40"
        >
          Yes, this was me
        </button>
        <button
          onClick={() => answer(false)}
          disabled={pending}
          className="rounded-lg bg-danger px-4 py-2 text-sm font-medium text-background disabled:opacity-40"
        >
          No, report fraud
        </button>
      </div>
      {error && <p className="mt-2 text-sm text-danger">{error}</p>}
    </article>
  );
}