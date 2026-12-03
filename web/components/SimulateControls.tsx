"use client";

import { useState, useTransition } from "react";
import { replayTransactions, type ReplayOutcome } from "@/app/actions";
import { formatMoney, merchantLabel } from "@/lib/format";

export function SimulateControls({ customerId, queued }: { customerId: number; queued: number }) {
  const [pending, startTransition] = useTransition();
  const [outcome, setOutcome] = useState<ReplayOutcome | null>(null);

  const run = (count: number) =>
    startTransition(async () => {
      setOutcome(await replayTransactions(customerId, count));
    });

  const done = outcome?.ok && outcome.finished;

  return (
    <div className="rounded-xl border border-dashed border-line p-4">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-sm text-muted">
          Demo: replay this customer&apos;s next real transactions from the dataset, as if they happened now.
        </span>
        <div className="ml-auto flex gap-2">
          <button
            onClick={() => run(1)}
            disabled={pending || queued === 0 || done}
            className="rounded-lg bg-accent px-3 py-1.5 text-sm font-medium text-background disabled:opacity-40"
          >
            {pending ? "Scoring…" : "Next transaction"}
          </button>
          <button
            onClick={() => run(10)}
            disabled={pending || queued === 0 || done}
            className="rounded-lg border border-line px-3 py-1.5 text-sm disabled:opacity-40"
          >
            Next 10
          </button>
        </div>
      </div>

      {queued === 0 && <p className="mt-3 text-sm text-muted">No queued transactions left. Re-run the seed script to reset.</p>}

      {outcome && !outcome.ok && <p className="mt-3 text-sm text-danger">{outcome.error}</p>}

      {outcome?.ok && outcome.results.length > 0 && (
        <ul className="mt-3 space-y-1 text-sm">
          {outcome.results.map((t) => (
            <li key={t.id} className="flex flex-wrap gap-x-3">
              <span className="tabular-nums">{formatMoney(t.amt)}</span>
              <span className="text-muted">{merchantLabel(t.merchant)}</span>
              <span
                className={t.tier === "high" ? "text-danger" : t.tier === "review" ? "text-warn" : "text-accent"}
              >
                {t.tier === "low" ? "approved" : `flagged (${t.tier})`}
              </span>
              {t.dataset_label === 1 && <span className="text-xs text-muted">dataset label: fraud</span>}
            </li>
          ))}
        </ul>
      )}
      {done && <p className="mt-2 text-sm text-muted">Reached the end of this customer&apos;s queue.</p>}
    </div>
  );
}