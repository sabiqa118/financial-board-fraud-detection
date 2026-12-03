import Link from "next/link";
import { getCustomers } from "@/lib/api";

export default async function AccountsPage() {
  const customers = await getCustomers();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Choose an account</h1>
        <p className="mt-2 max-w-2xl text-muted">
          Each account is a card from the dataset with its real transaction history. New transactions are scored by
          the model against that customer&apos;s own spending, and unusual ones ask &ldquo;Is this you?&rdquo;.
        </p>
      </div>

      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {customers.map((c) => (
          <li key={c.id}>
            <Link
              href={`/customers/${c.id}`}
              className="block rounded-xl border border-line bg-panel p-5 transition hover:border-accent"
            >
              <div className="flex items-start justify-between">
                <div>
                  <div className="font-semibold">
                    {c.first_name} {c.last_name}
                  </div>
                  <div className="text-sm text-muted">
                    {c.city}
                    {c.state ? `, ${c.state}` : ""}
                  </div>
                </div>
                <span className="font-mono text-sm text-muted">•••• {c.card_last4}</span>
              </div>
              <div className="mt-4 flex gap-4 text-sm">
                <span className={c.pending_reviews > 0 ? "text-warn" : "text-muted"}>
                  {c.pending_reviews} open alert{c.pending_reviews === 1 ? "" : "s"}
                </span>
                <span className="text-muted">{c.queued} queued for replay</span>
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}