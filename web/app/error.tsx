"use client"; // Error boundaries must be Client Components

import { useEffect } from "react";

export default function ErrorPage({ error, retry }: { error: unknown; retry: () => void }) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <div className="mx-auto max-w-xl rounded-xl border border-danger/40 bg-danger/5 p-6">
      <h2 className="text-lg font-semibold">Something went wrong</h2>
      <p className="mt-2 text-sm text-muted">
        Most often the FastAPI service is not running or <code className="font-mono">API_URL</code> in{" "}
        <code className="font-mono">web/.env.local</code> points to the wrong address. On a free hosting plan the API
        may also be waking up, which can take up to a minute.
      </p>
      {process.env.NODE_ENV === "development" && error instanceof Error && (
        <pre className="mt-3 overflow-x-auto text-xs text-danger">{error.message}</pre>
      )}
      <button onClick={() => retry()} className="mt-4 rounded-lg bg-accent px-4 py-2 text-sm font-medium text-background">
        Try again
      </button>
    </div>
  );
}