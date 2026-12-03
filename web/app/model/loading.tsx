export default function Loading() {
  return (
    <div className="animate-pulse space-y-4">
      <div className="h-8 w-64 rounded bg-panel" />
      <div className="h-4 w-96 rounded bg-panel" />
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="h-28 rounded-xl bg-panel" />
        <div className="h-28 rounded-xl bg-panel" />
        <div className="h-28 rounded-xl bg-panel" />
      </div>
    </div>
  );
}