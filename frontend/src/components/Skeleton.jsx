export function SkeletonCard() {
  return <div className="h-32 animate-pulse rounded-2xl border border-white/10 bg-[#121B20]" />;
}

export function SkeletonList({ count = 3 }) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="h-40 animate-pulse rounded-2xl border border-white/10 bg-[#121B20]" />
      ))}
    </div>
  );
}
