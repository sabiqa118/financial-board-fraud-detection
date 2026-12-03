// Small presentational pieces used across pages (server-safe, no hooks).

import type { Status, Tier } from "@/lib/api";

export function Panel({ title, children, className = "" }: { title?: string; children: React.ReactNode; className?: string }) {
  return (
    <section className={`rounded-xl border border-line bg-panel p-5 ${className}`}>
      {title && <h2 className="mb-4 text-xs font-semibold uppercase tracking-widest text-muted">{title}</h2>}
      {children}
    </section>
  );
}

export function Stat({ label, value, tone = "default" }: { label: string; value: string; tone?: "default" | "accent" | "warn" }) {
  const color = tone === "accent" ? "text-accent" : tone === "warn" ? "text-warn" : "text-foreground";
  return (
    <div className="rounded-xl border border-line bg-panel p-4">
      <div className="text-xs uppercase tracking-widest text-muted">{label}</div>
      <div className={`mt-2 text-2xl font-semibold ${color}`}>{value}</div>
    </div>
  );
}

const TIER_STYLE: Record<Tier, string> = {
  low: "bg-accent/10 text-accent",
  review: "bg-warn/15 text-warn",
  high: "bg-danger/15 text-danger",
};

export function TierBadge({ tier }: { tier: Tier | null }) {
  if (!tier) return <span className="text-muted">–</span>;
  return <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${TIER_STYLE[tier]}`}>{tier}</span>;
}

const STATUS_LABEL: Record<Status, [string, string]> = {
  history: ["imported", "text-muted"],
  scored: ["ok", "text-accent"],
  pending_review: ["needs answer", "text-warn"],
  confirmed: ["you confirmed", "text-accent"],
  reported_fraud: ["reported fraud", "text-danger"],
};

export function StatusLabel({ status }: { status: Status }) {
  const [label, color] = STATUS_LABEL[status];
  return <span className={`text-xs ${color}`}>{label}</span>;
}

/** Horizontal bars, e.g. spending per category. */
export function BarList({ items }: { items: { label: string; value: number; display: string }[] }) {
  const max = Math.max(...items.map((i) => i.value), 1);
  return (
    <ul className="space-y-3">
      {items.map((item) => (
        <li key={item.label}>
          <div className="mb-1 flex justify-between text-sm">
            <span>{item.label}</span>
            <span className="tabular-nums text-muted">{item.display}</span>
          </div>
          <div className="h-2 rounded-full bg-line">
            <div className="h-2 rounded-full bg-accent" style={{ width: `${(item.value / max) * 100}%` }} />
          </div>
        </li>
      ))}
    </ul>
  );
}

/** Vertical bars, e.g. spending per month. */
export function ColumnChart({ items }: { items: { label: string; value: number; display: string }[] }) {
  const max = Math.max(...items.map((i) => i.value), 1);
  return (
    <div className="flex h-48 items-end gap-2">
      {items.map((item) => (
        <div key={item.label} className="flex h-full flex-1 flex-col items-center justify-end gap-1" title={`${item.label}: ${item.display}`}>
          <div className="w-full rounded-t bg-accent/80" style={{ height: `${Math.max((item.value / max) * 100, 2)}%` }} />
          <span className="text-[10px] text-muted">{item.label}</span>
        </div>
      ))}
    </div>
  );
}