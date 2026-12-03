import type { Transaction } from "@/lib/api";
import { categoryLabel, formatDateTime, formatMoney, merchantLabel } from "@/lib/format";
import { StatusLabel, TierBadge } from "@/components/ui";

export function TransactionTable({ transactions }: { transactions: Transaction[] }) {
  if (transactions.length === 0) return <p className="text-sm text-muted">No transactions yet.</p>;

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead className="text-left text-xs uppercase tracking-widest text-muted">
          <tr className="border-b border-line">
            <th className="py-2 pr-4 font-medium">When</th>
            <th className="py-2 pr-4 font-medium">Merchant</th>
            <th className="py-2 pr-4 font-medium">Category</th>
            <th className="py-2 pr-4 text-right font-medium">Amount</th>
            <th className="py-2 pr-4 text-right font-medium">Score</th>
            <th className="py-2 pr-4 font-medium">Risk</th>
            <th className="py-2 pr-4 font-medium">Status</th>
            <th className="py-2 font-medium" title="Ground truth from the dataset, shown for the demo only">
              Label
            </th>
          </tr>
        </thead>
        <tbody>
          {transactions.map((t) => (
            <tr key={t.id} className="border-b border-line/60">
              <td className="whitespace-nowrap py-2 pr-4 text-muted">{formatDateTime(t.trans_time)}</td>
              <td className="py-2 pr-4">{merchantLabel(t.merchant)}</td>
              <td className="py-2 pr-4 text-muted">{categoryLabel(t.category)}</td>
              <td className="py-2 pr-4 text-right tabular-nums">{formatMoney(t.amt)}</td>
              <td className="py-2 pr-4 text-right tabular-nums text-muted">{t.score === null ? "–" : t.score.toFixed(3)}</td>
              <td className="py-2 pr-4">
                <TierBadge tier={t.tier} />
              </td>
              <td className="py-2 pr-4">
                <StatusLabel status={t.status} />
              </td>
              <td className="py-2 text-xs">
                {t.is_fraud_label === 1 ? <span className="text-danger">fraud</span> : <span className="text-muted">–</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}