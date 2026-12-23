export function SkeletonCard() {
  return (
    <div className="animate-pulse rounded-2xl border border-slate-200 bg-white p-5">
      <div className="h-4 w-1/3 rounded bg-slate-200" />
      <div className="mt-3 h-7 w-1/2 rounded bg-slate-200" />
      <div className="mt-4 h-3 w-full rounded bg-slate-100" />
    </div>
  );
}

export function SkeletonList({ count = 3 }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="animate-pulse rounded-2xl border border-slate-200 bg-white p-4"
        >
          <div className="flex items-center justify-between">
            <div className="h-4 w-48 rounded bg-slate-200" />
            <div className="h-5 w-20 rounded-full bg-slate-100" />
          </div>
          <div className="mt-3 h-3 w-3/4 rounded bg-slate-100" />
        </div>
      ))}
    </div>
  );
}
