import Link from "next/link";
import { notFound } from "next/navigation";
import { getAlerts, getCustomers, getSummary, getTransactions } from "@/lib/api";
import { categoryLabel, formatDateTime, formatMoney, formatMonth } from "@/lib/format";
import { AlertCard } from "@/components/AlertCard";
import { SimulateControls } from "@/components/SimulateControls";
import { TransactionTable } from "@/components/TransactionTable";
import { BarList, ColumnChart, Panel, Stat } from "@/components/ui";

export default async function CustomerPage({ params }: PageProps<"/customers/[id]">) {
  const { id: rawId } = await params;
  const id = Number(rawId);
  if (!Number.isInteger(id)) notFound();

  const customers = await getCustomers();
  const listing = customers.find((c) => c.id === id);
  if (!listing) notFound();

  const [summary, alerts, transactions] = await Promise.all([
    getSummary(id),
    getAlerts(id),
    getTransactions(id, 50),
  ]);

  const spent30 = summary.by_category.reduce((sum, c) => sum + c.total, 0);
  const count30 = summary.by_category.reduce((sum, c) => sum + c.n, 0);
  const reported = transactions.filter((t) => t.status === "reported_fraud").length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <Link href="/" className="text-sm text-muted hover:text-foreground">
            ← All accounts
          </Link>
          <h1 className="mt-1 text-3xl font-semibold tracking-tight">
            {summary.customer.first_name} {summary.customer.last_name}
          </h1>
          <p className="text-muted">
            Card •••• {summary.customer.card_last4}
            {summary.as_of && <> · data up to {formatDateTime(summary.as_of)}</>}
          </p>
        </div>
      </div>

      <SimulateControls customerId={id} queued={listing.queued} />

      {alerts.length > 0 && (
        <div className="space-y-3">
          {alerts.map((t) => (
            <AlertCard key={t.id} transaction={t} />
          ))}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Spent, last 30 days" value={formatMoney(spent30)} />
        <Stat label="Purchases, last 30 days" value={String(count30)} />
        <Stat label="Open alerts" value={String(alerts.length)} tone={alerts.length ? "warn" : "default"} />
        <Stat label="Reported fraud (recent)" value={String(reported)} tone={reported ? "warn" : "default"} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Spending by category · last 30 days">
          {summary.by_category.length ? (
            <BarList
              items={summary.by_category.map((c) => ({
                label: categoryLabel(c.category),
                value: c.total,
                display: formatMoney(c.total),
              }))}
            />
          ) : (
            <p className="text-sm text-muted">No spending in this period.</p>
          )}
        </Panel>
        <Panel title="Spending by month">
          <ColumnChart
            items={summary.by_month.map((m) => ({
              label: formatMonth(m.month),
              value: m.total,
              display: formatMoney(m.total),
            }))}
          />
        </Panel>
      </div>

      <Panel title="Latest transactions">
        <TransactionTable transactions={transactions} />
      </Panel>
    </div>
  );
}