import { getModelInfo } from "@/lib/api";
import { formatPercent } from "@/lib/format";
import { BarList, Panel, Stat } from "@/components/ui";

const FEATURE_LABELS: Record<string, string> = {
  amt: "Amount",
  hour: "Hour of day",
  day_of_week: "Day of week",
  age: "Customer age",
  city_pop: "City population",
  distance_km: "Distance to merchant",
  amt_ratio_user: "Amount vs. customer's usual",
  amt_ratio_cat: "Amount vs. usual in category",
  first_in_category: "First purchase in category",
  secs_since_prev: "Time since previous purchase",
  n_txn_1h: "Purchases in last hour",
  n_txn_24h: "Purchases in last 24h",
  amt_sum_24h: "Amount spent in last 24h",
  category: "Category",
  gender: "Gender",
};

function PrCurve({ precision, recall }: { precision: number[]; recall: number[] }) {
  const w = 480;
  const h = 300;
  const pad = 40;
  const x = (r: number) => pad + r * (w - pad * 1.5);
  const y = (p: number) => h - pad - p * (h - pad * 1.5);
  const points = recall.map((r, i) => `${x(r).toFixed(1)},${y(precision[i]).toFixed(1)}`).join(" ");
  const ticks = [0, 0.25, 0.5, 0.75, 1];

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="w-full" role="img" aria-label="Precision-recall curve of model v2">
      {ticks.map((t) => (
        <g key={t} className="text-[10px]">
          <line x1={x(0)} x2={x(1)} y1={y(t)} y2={y(t)} stroke="var(--color-line)" />
          <text x={pad - 8} y={y(t) + 3} textAnchor="end" fill="var(--color-muted)">
            {t}
          </text>
          <text x={x(t)} y={h - pad + 16} textAnchor="middle" fill="var(--color-muted)">
            {t}
          </text>
        </g>
      ))}
      <polyline points={points} fill="none" stroke="var(--color-accent)" strokeWidth={2.5} />
      <text x={(x(0) + x(1)) / 2} y={h - 4} textAnchor="middle" fill="var(--color-muted)" className="text-[11px]">
        Recall (share of fraud caught)
      </text>
      <text
        x={12}
        y={(y(0) + y(1)) / 2}
        textAnchor="middle"
        fill="var(--color-muted)"
        className="text-[11px]"
        transform={`rotate(-90 12 ${(y(0) + y(1)) / 2})`}
      >
        Precision
      </text>
    </svg>
  );
}

export default async function ModelPage() {
  const { metrics, thresholds, pr_curve } = await getModelInfo();
  const { v1, v2 } = metrics;

  const rows: [string, (m: typeof v1) => string][] = [
    ["PR-AUC", (m) => m.pr_auc.toFixed(3)],
    ["Precision (block tier)", (m) => m.block.precision.toFixed(2)],
    ["Recall (block tier)", (m) => m.block.recall.toFixed(2)],
    ["Precision (review tier)", (m) => m.review.precision.toFixed(2)],
    ["Recall (review tier)", (m) => m.review.recall.toFixed(2)],
    ["Transactions flagged for review", (m) => formatPercent(m.review.flagged_share, 2)],
  ];

  const importance = Object.entries(metrics.feature_importance_v2).slice(0, 10);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Model evaluation</h1>
        <p className="mt-2 max-w-3xl text-muted">
          XGBoost, trained on 2019 to mid-2020 and evaluated once on later transactions it never saw. Version{" "}
          <code className="font-mono text-foreground">{metrics.model_version}</code>.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat label="PR-AUC (test)" value={v2.pr_auc.toFixed(3)} tone="accent" />
        <Stat label="Block threshold" value={thresholds.block.toFixed(3)} />
        <Stat label="Review threshold" value={thresholds.review.toFixed(3)} />
      </div>

      <Panel title="Why not accuracy?">
        <p className="max-w-3xl text-sm leading-relaxed">
          Fewer than 1% of transactions are fraud, so a model that never flags anything is over 99% accurate and
          useless. The numbers that matter are <strong>precision</strong> (of the flagged transactions, how many are
          really fraud: false alarms annoy customers) and <strong>recall</strong> (of all fraud, how much is caught:
          misses cost money). PR-AUC summarises that trade-off across all thresholds. Both thresholds were chosen on a
          validation period before the test set was touched: <em>block</em> maximises F1, and <em>review</em> is the
          highest threshold that still caught {formatPercent(thresholds.review_target_recall, 0)} of fraud on
          validation.
        </p>
      </Panel>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="v1 vs v2 on the test set">
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase tracking-widest text-muted">
              <tr className="border-b border-line">
                <th className="py-2 font-medium">Metric</th>
                <th className="py-2 text-right font-medium">v1: transaction only</th>
                <th className="py-2 text-right font-medium">v2: + customer history</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(([label, get]) => (
                <tr key={label} className="border-b border-line/60">
                  <td className="py-2">{label}</td>
                  <td className="py-2 text-right tabular-nums text-muted">{get(v1)}</td>
                  <td className="py-2 text-right font-medium tabular-nums">{get(v2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>

        <Panel title="Precision-recall curve (v2, test set)">
          <PrCurve precision={pr_curve.precision} recall={pr_curve.recall} />
        </Panel>
      </div>

      <Panel title="What the model relies on (v2, share of total gain)">
        <BarList
          items={importance.map(([feature, share]) => ({
            label: FEATURE_LABELS[feature] ?? feature,
            value: share,
            display: formatPercent(share),
          }))}
        />
      </Panel>

      <p className="text-xs text-muted">
        Caveat: the data is simulated, and fraud in this generator comes in fast bursts, which favours the
        spending-speed features. Real fraud is harder to separate.
      </p>
    </div>
  );
}